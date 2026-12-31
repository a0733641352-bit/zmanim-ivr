from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Zmanim IVR"
    database_path: str = "./data/zmanim.sqlite3"
    database_url: str | None = None
    api_secret: str = ""
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
