FROM python:3.12-slim AS base

# Prevent Python from writing .pyc files and enable unbuffered logging.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install build/runtime dependencies needed by psycopg2.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq5 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY migrations ./migrations
COPY alembic.ini entrypoint.sh ./
RUN chmod +x entrypoint.sh

# Run as a non-root user for better security.
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000

# Runs `alembic upgrade head` then launches uvicorn.
CMD ["./entrypoint.sh"]
