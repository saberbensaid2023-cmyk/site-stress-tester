from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    telegram_bot_token: str = ""
    webhook_secret: str = ""
    public_base_url: str = ""
    database_path: str = "/var/data/jobs.sqlite3"
    k6_bin: str = "/usr/bin/k6"

settings = Settings()
