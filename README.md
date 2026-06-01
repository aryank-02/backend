# Inventory & Order Management API

A RESTful backend for managing products, customers, and orders with automatic
inventory tracking. Built with **FastAPI**, **SQLAlchemy 2**, and **PostgreSQL**.

## Features

- **Products** — full CRUD with unique SKU enforcement and non-negative stock/price constraints.
- **Customers** — create, list, fetch, and delete (guarded against deleting customers with orders).
- **Orders** — multi-line orders with:
  - concurrency-safe stock validation and decrement (row-level locking),
  - automatic total calculation,
  - stock restoration when an order is cancelled.
- **Dashboard** — aggregate counts and a low-stock report.
- **Operational basics** — structured JSON logging, per-client rate limiting, health checks, and Alembic migrations.

## Tech Stack

| Concern | Choice |
| --- | --- |
| Framework | FastAPI |
| ORM | SQLAlchemy 2.0 |
| Validation | Pydantic v2 |
| Database | PostgreSQL |
| Migrations | Alembic |
| Rate limiting | SlowAPI |
| Packaging | uv / `requirements.txt` |

## Getting Started

### Prerequisites
- Python 3.12
- A reachable PostgreSQL instance

### Setup

```bash
# 1. Create the environment and install dependencies (uv)
uv venv
source .venv/bin/activate
uv pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env
# For a local (non-Docker) database, set POSTGRES_HOST=localhost

# 3. Apply migrations
alembic upgrade head

# 4. Run the API (http://localhost:8000, docs at /docs)
uvicorn app.main:app --reload
```

### Seed demo data (optional)

```bash
python seed.py
```

## Configuration

All settings are environment-driven (see `.env.example`). No credentials are hardcoded.

| Variable | Description | Default |
| --- | --- | --- |
| `DATABASE_URL` | Full DB URL (overrides the parts below) | — |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | DB credentials | `postgres` / `postgres` / `inventory_management_db` |
| `POSTGRES_HOST` / `POSTGRES_PORT` | DB connection target (`localhost` for native, `db` for Docker) | `db` / `5432` |
| `CORS_ORIGINS` | Comma-separated allowed origins, or `*` | `*` |
| `LOW_STOCK_THRESHOLD` | Stock level flagged as "low" | `10` |
| `LOG_LEVEL` | Logging verbosity | `INFO` |
| `RATE_LIMIT` | Default per-client rate limit | `100/minute` |

## API Reference

Base URL: `http://localhost:8000` · Interactive docs at `/docs`.

| Method | Endpoint | Description |
| --- | --- | --- |
| `POST` | `/products` | Create a product |
| `GET` | `/products` | List products (`?limit=&offset=`) |
| `GET` | `/products/{id}` | Get a product |
| `PUT` | `/products/{id}` | Update a product |
| `DELETE` | `/products/{id}` | Delete a product |
| `POST` | `/customers` | Create a customer |
| `GET` | `/customers` | List customers (`?limit=&offset=`) |
| `GET` | `/customers/{id}` | Get a customer |
| `DELETE` | `/customers/{id}` | Delete a customer |
| `POST` | `/orders` | Create an order |
| `GET` | `/orders` | List orders (`?limit=&offset=`) |
| `GET` | `/orders/{id}` | Get an order |
| `DELETE` | `/orders/{id}` | Cancel/delete an order (restores stock) |
| `GET` | `/dashboard` | Summary stats + low stock |
| `GET` | `/health` | Health check |

## Docker

```bash
docker build -t inventory-backend .
docker run -p 8000:8000 --env-file .env inventory-backend
```

The container runs `alembic upgrade head` on startup before launching the server.

## Project Structure

```
backend/
├── app/
│   ├── main.py            # App assembly: CORS, rate limiting, logging, dashboard
│   ├── config.py          # Environment-based settings
│   ├── database.py        # SQLAlchemy engine/session
│   ├── logging_config.py  # Structured JSON logging
│   ├── common.py          # Shared pagination & lookup helpers
│   ├── models.py          # ORM models + constraints
│   ├── schemas.py         # Pydantic schemas
│   ├── routers/           # products, customers, orders
│   └── services/          # order business logic
├── migrations/            # Alembic migrations
├── seed.py                # Idempotent demo data seeder
├── Dockerfile
├── entrypoint.sh
└── requirements.txt
```
