import os
from pathlib import Path


def _load_env_file() -> None:
    env_path = Path(".env")
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env_file()


class Settings:
    telegram_bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "")
    webhook_secret = os.getenv("WEBHOOK_SECRET", "")
    public_base_url = os.getenv("PUBLIC_BASE_URL", "")
    database_path = os.getenv("DATABASE_PATH", "./data/jobs.sqlite3")
    k6_bin = os.getenv("K6_BIN", "")


settings = Settings()
