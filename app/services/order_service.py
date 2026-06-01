"""Business logic for orders.

Keeping this out of the router keeps the HTTP layer thin and makes the
inventory/pricing rules unit-testable without spinning up the API.
"""
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from .. import models, schemas
from ..logging_config import logger


def order_query(db: Session):
    """Base query that eagerly loads relations to avoid N+1 lookups."""
    return db.query(models.Order).options(
        joinedload(models.Order.customer),
        joinedload(models.Order.items).joinedload(models.OrderItem.product),
    )


def _merge_line_quantities(items: list[schemas.OrderItemCreate]) -> dict[int, int]:
    """Combine duplicate product lines so stock checks use the true total."""
    requested: dict[int, int] = {}
    for item in items:
        requested[item.product_id] = requested.get(item.product_id, 0) + item.quantity
    return requested


def create_order(db: Session, payload: schemas.OrderCreate) -> models.Order:
    customer = db.get(models.Customer, payload.customer_id)
    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer with id {payload.customer_id} not found",
        )

    requested = _merge_line_quantities(payload.items)

    order = models.Order(customer_id=customer.id, total_amount=Decimal("0"))
    total = Decimal("0")

    # Lock product rows in a deterministic order (by id) for the lifetime of the
    # transaction. This prevents the read-modify-write race where two concurrent
    # orders both pass the stock check and oversell. Sorting by id also avoids
    # deadlocks between transactions that touch overlapping products.
    for product_id in sorted(requested):
        qty = requested[product_id]
        product = (
            db.query(models.Product)
            .filter(models.Product.id == product_id)
            .with_for_update()
            .first()
        )
        if product is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Product with id {product_id} not found",
            )
        if product.quantity < qty:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Insufficient stock for product '{product.name}'. "
                    f"Requested {qty}, available {product.quantity}"
                ),
            )

        product.quantity -= qty
        line_total = product.price * qty
        total += line_total

        order.items.append(
            models.OrderItem(
                product_id=product.id,
                quantity=qty,
                unit_price=product.price,
            )
        )

    order.total_amount = total
    db.add(order)
    db.commit()

    logger.info(
        "order_created",
        extra={"extra_fields": {"order_id": order.id, "customer_id": customer.id, "total": str(total)}},
    )

    return order_query(db).filter(models.Order.id == order.id).first()


def delete_order(db: Session, order_id: int) -> None:
    order = db.get(models.Order, order_id)
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order with id {order_id} not found",
        )

    # Cancelling an order returns reserved stock to inventory. Lock the product
    # rows so the restock is atomic against concurrent orders.
    for item in order.items:
        product = (
            db.query(models.Product)
            .filter(models.Product.id == item.product_id)
            .with_for_update()
            .first()
        )
        if product is not None:
            product.quantity += item.quantity

    db.delete(order)
    db.commit()

    logger.info("order_deleted", extra={"extra_fields": {"order_id": order_id}})
