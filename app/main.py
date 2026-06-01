import time

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address
from sqlalchemy.orm import Session

from . import models, schemas
from .config import settings
from .database import get_db
from .logging_config import configure_logging
from .routers import customers, orders, products

logger = configure_logging(settings.log_level)

# Apply a sensible default rate limit to every route (slowapi reads the limit
# from `default_limits`); individual routes can override with @limiter.limit.
limiter = Limiter(key_func=get_remote_address, default_limits=[settings.rate_limit])

# Schema management is handled by Alembic migrations (`alembic upgrade head`),
# not auto-create, so the schema can evolve safely in production.

app = FastAPI(
    title="Inventory & Order Management API",
    description="A simple inventory and order management system.",
    version="1.0.0",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    # Wildcard origins and credentials are mutually exclusive per the CORS spec;
    # only enable credentials when origins are explicitly allow-listed.
    allow_credentials=settings.cors_origin_list != ["*"],
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    logger.info(
        "request",
        extra={
            "extra_fields": {
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            }
        },
    )
    return response


app.include_router(products.router)
app.include_router(customers.router)
app.include_router(orders.router)


@app.get("/", tags=["health"])
def root():
    return {"status": "ok", "service": "inventory-order-management-api"}


@app.get("/health", tags=["health"])
def health():
    return {"status": "healthy"}


@app.get("/dashboard", response_model=schemas.DashboardSummary, tags=["dashboard"])
def dashboard(db: Session = Depends(get_db)):
    total_products = db.query(models.Product).count()
    total_customers = db.query(models.Customer).count()
    total_orders = db.query(models.Order).count()
    low_stock = (
        db.query(models.Product)
        .filter(models.Product.quantity <= settings.low_stock_threshold)
        .order_by(models.Product.quantity)
        .all()
    )
    return schemas.DashboardSummary(
        total_products=total_products,
        total_customers=total_customers,
        total_orders=total_orders,
        low_stock_products=low_stock,
    )
