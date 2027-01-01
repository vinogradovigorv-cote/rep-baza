from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="REP_BAZA_",
        extra="ignore",
    )

    app_name: str = "Rep-Baza"
    environment: str = "development"
    database_url: str | None = None


settings = Settings()
