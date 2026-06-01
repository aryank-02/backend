"""Seed the database with demo data.

Idempotent and safe to re-run:
  * Products / customers are matched by their natural key (SKU / email);
    existing rows are left untouched.
  * Demo orders are only created when the orders table is empty, so re-running
    won't pile up duplicate orders or double-decrement stock.

Usage (from the backend/ directory, with the DB reachable):
    python seed.py
    # or, with uv:
    uv run python seed.py
"""
from decimal import Decimal

from app import models, schemas
from app.database import SessionLocal
from app.services import order_service

DEMO_PRODUCTS = [
    {"name": "Wireless Mouse", "sku": "WM-001", "price": Decimal("24.99"), "quantity": 150},
    {"name": "Mechanical Keyboard", "sku": "KB-100", "price": Decimal("79.50"), "quantity": 80},
    {"name": "27\" 4K Monitor", "sku": "MON-27K", "price": Decimal("329.00"), "quantity": 25},
    {"name": "USB-C Hub", "sku": "HUB-7P", "price": Decimal("45.00"), "quantity": 8},
    {"name": "Noise-Cancelling Headphones", "sku": "HP-NC1", "price": Decimal("199.99"), "quantity": 40},
    {"name": "Laptop Stand", "sku": "LS-AL2", "price": Decimal("34.95"), "quantity": 5},
    {"name": "Webcam 1080p", "sku": "CAM-1080", "price": Decimal("59.00"), "quantity": 60},
    {"name": "Desk Mat (XL)", "sku": "DM-XL", "price": Decimal("19.99"), "quantity": 200},
]

DEMO_CUSTOMERS = [
    {"full_name": "Jane Doe", "email": "jane.doe@example.com", "phone": "+1 555 010 1234"},
    {"full_name": "Carlos Ramirez", "email": "carlos.ramirez@example.com", "phone": "+1 555 020 5678"},
    {"full_name": "Aisha Khan", "email": "aisha.khan@example.com", "phone": "+1 555 030 9012"},
    {"full_name": "Tom Becker", "email": "tom.becker@example.com", "phone": "+1 555 040 3456"},
]

# Each order references products by SKU and a customer by email.
DEMO_ORDERS = [
    {"customer_email": "jane.doe@example.com", "items": [("WM-001", 2), ("KB-100", 1)]},
    {"customer_email": "carlos.ramirez@example.com", "items": [("MON-27K", 1), ("HUB-7P", 1)]},
    {"customer_email": "aisha.khan@example.com", "items": [("HP-NC1", 1), ("DM-XL", 3)]},
]


def seed_products(db) -> dict[str, models.Product]:
    by_sku: dict[str, models.Product] = {}
    for data in DEMO_PRODUCTS:
        product = db.query(models.Product).filter_by(sku=data["sku"]).first()
        if product is None:
            product = models.Product(**data)
            db.add(product)
            print(f"  + product {data['sku']} ({data['name']})")
        by_sku[data["sku"]] = product
    db.commit()
    return by_sku


def seed_customers(db) -> dict[str, models.Customer]:
    by_email: dict[str, models.Customer] = {}
    for data in DEMO_CUSTOMERS:
        customer = db.query(models.Customer).filter_by(email=data["email"]).first()
        if customer is None:
            customer = models.Customer(**data)
            db.add(customer)
            print(f"  + customer {data['email']} ({data['full_name']})")
        by_email[data["email"]] = customer
    db.commit()
    return by_email


def seed_orders(db, products_by_sku, customers_by_email) -> None:
    existing = db.query(models.Order).count()
    if existing:
        print(f"  = {existing} order(s) already present, skipping demo orders")
        return

    for spec in DEMO_ORDERS:
        customer = customers_by_email[spec["customer_email"]]
        items = [
            schemas.OrderItemCreate(product_id=products_by_sku[sku].id, quantity=qty)
            for sku, qty in spec["items"]
        ]
        payload = schemas.OrderCreate(customer_id=customer.id, items=items)
        order = order_service.create_order(db, payload)
        print(f"  + order #{order.id} for {customer.email} (total {order.total_amount})")


def main() -> None:
    db = SessionLocal()
    try:
        print("Seeding demo data...")
        products = seed_products(db)
        customers = seed_customers(db)
        seed_orders(db, products, customers)
        print("Done.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
