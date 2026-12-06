from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str

    # Log every SQL statement. Off by default: ingestion inserts hundreds of rows.
    sql_echo: bool = False

    # How often the worker runs ingestion.
    ingest_interval_minutes: int = 30

    # Bluesky login for the scraper. Use an app password, never your real password.
    # Optional so the API can still start without them.
    bluesky_handle: str | None = None
    bluesky_app_password: str | None = None

    # Sentiment service. Inside Docker, compose overrides this with http://ml-service:8001.
    ml_service_url: str = "http://localhost:8001"

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
