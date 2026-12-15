import asyncio
import logging

import httpx

from . import db
from .config import settings
from .phone_bot import handle_update

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
# HTTPX logs request URLs containing the Telegram bot token; never print them.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
log = logging.getLogger("site-stress-tester")


async def run() -> None:
    token = settings.telegram_bot_token.strip()
    if not token:
        raise SystemExit("ضع TELEGRAM_BOT_TOKEN في ملف .env أولاً.")

    api = f"https://api.telegram.org/bot{token}"
    timeout = httpx.Timeout(35.0, connect=10.0)

    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(f"{api}/deleteWebhook", json={"drop_pending_updates": False})
        response.raise_for_status()
        if not response.json().get("ok"):
            raise RuntimeError("تعذر تفعيل Telegram polling.")

        db.init_db()
        db.mark_interrupted_jobs()
        offset = 0
        log.info("Telegram polling started. Keep this process running.")

        while True:
            try:
                response = await client.get(
                    f"{api}/getUpdates",
                    params={"timeout": 25, "offset": offset,
                            "allowed_updates": '["message","edited_message"]'},
                )
                response.raise_for_status()
                payload = response.json()
                if not payload.get("ok"):
                    raise RuntimeError(str(payload))
                for update in payload.get("result", []):
                    offset = max(offset, int(update["update_id"]) + 1)
                    await handle_update(update, client)
            except asyncio.CancelledError:
                raise
            except (httpx.HTTPError, RuntimeError, ValueError) as exc:
                log.warning("Telegram polling error: %s", exc)
                await asyncio.sleep(4)


if __name__ == "__main__":
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        log.info("Polling stopped.")
