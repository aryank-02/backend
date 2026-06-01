"""Shared helpers reused across routers."""
from dataclasses import dataclass
from typing import TypeVar

from fastapi import HTTPException, Query, status
from sqlalchemy.orm import Session

from .database import Base

ModelT = TypeVar("ModelT", bound=Base)

# Bounds for list pagination so a single request can never load an unbounded
# result set into memory.
DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 200


@dataclass
class Pagination:
    limit: int
    offset: int


def pagination_params(
    limit: int = Query(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    offset: int = Query(0, ge=0),
) -> Pagination:
    """FastAPI dependency that provides validated limit/offset values."""
    return Pagination(limit=limit, offset=offset)


def get_or_404(db: Session, model: type[ModelT], item_id: int) -> ModelT:
    """Fetch a row by primary key or raise a 404 with a consistent message."""
    instance = db.get(model, item_id)
    if instance is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{model.__name__} with id {item_id} not found",
        )
    return instance
