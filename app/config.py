from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Full database URL takes precedence if provided (e.g. on Render/Railway).
    database_url: str | None = None

    # Individual Postgres parts used to build a URL when DATABASE_URL is absent.
    postgres_user: str = "postgres"
    postgres_password: str = "postgres"
    postgres_db: str = "inventory_management_db"
    postgres_host: str = "db"
    postgres_port: int = 5432

    # Comma-separated list of allowed CORS origins ("*" allows all).
    cors_origins: str = "*"

    low_stock_threshold: int = 10

    # Logging verbosity (DEBUG/INFO/WARNING/ERROR).
    log_level: str = "INFO"

    # Default rate limit applied to every endpoint (slowapi syntax).
    rate_limit: str = "100/minute"

    @property
    def sqlalchemy_database_uri(self) -> str:
        if self.database_url:
            # Normalise the scheme some providers use.
            return self.database_url.replace("postgres://", "postgresql://", 1)
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def cors_origin_list(self) -> list[str]:
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
