import asyncio
import secrets
from contextlib import asynccontextmanager
from urllib.parse import quote
import httpx
import dns.resolver
from fastapi import FastAPI, Header, HTTPException, Request
from .config import settings
from . import db
from .security import normalize_domain, validate_public_domain
from .loadtest import run_test

running_chats: set[int] = set()

async def telegram_send(chat_id: int, text: str):
    if not settings.telegram_bot_token:
        return
    async with httpx.AsyncClient(timeout=15) as client:
        await client.post(
            f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage",
            json={"chat_id": chat_id, "text": text}
        )

async def handle_update(update: dict):
    message = update.get("message") or update.get("edited_message")
    if not message or not message.get("text") or not message.get("chat"):
        return
    chat_id = int(message["chat"]["id"])
    parts = message["text"].strip().split()
    command = parts[0].split("@")[0].lower()
    if command == "/start":
        await telegram_send(chat_id, "بوت اختبار حمل محدود للمواقع التي تملكها أو لديك إذن مكتوب لاختبارها.\n"
            "/verify example.com — إنشاء رمز DNS\n/confirm example.com — تأكيد الملكية\n"
            "/test example.com — اختبار محدود لمدة 70 ثانية\n/status — آخر نتيجة")
    elif command == "/verify" and len(parts) == 2:
        try:
            domain = normalize_domain(parts[1])
            validate_public_domain(domain)
            token = "site-stress-verification=" + secrets.token_urlsafe(24)
            db.save_challenge(chat_id, domain, token)
            await telegram_send(chat_id, f"أضف سجل TXT ثم نفّذ /confirm {domain}\n"
                f"الاسم: _site-stress.{domain}\nالقيمة: {token}")
        except Exception as exc:
            await telegram_send(chat_id, str(exc))
    elif command == "/confirm" and len(parts) == 2:
        try:
            domain = normalize_domain(parts[1])
            record = db.get_domain(chat_id, domain)
            if not record:
                raise ValueError("أنشئ رمز التحقق أولاً باستخدام /verify.")
            answers = dns.resolver.resolve(f"_site-stress.{domain}", "TXT", lifetime=6)
            found = any(record["token"] in b"".join(item.strings).decode("utf-8", errors="ignore")
                        for item in answers)
            if not found:
                raise ValueError("لم أجد رمز TXT بعد. تحقق من الاسم والقيمة وانتظر انتشار DNS.")
            db.mark_verified(chat_id, domain)
            await telegram_send(chat_id, f"تم إثبات ملكية {domain}. استخدم /test {domain}.")
        except Exception as exc:
            await telegram_send(chat_id, str(exc))
    elif command == "/test" and len(parts) == 2:
        try:
            domain = normalize_domain(parts[1])
            record = db.get_domain(chat_id, domain)
            if not record or not record["verified"]:
                raise ValueError("أثبت ملكية النطاق أولاً باستخدام /verify ثم /confirm.")
            if chat_id in running_chats or db.active_jobs():
                raise ValueError("يوجد اختبار جارٍ حالياً. انتظر حتى ينتهي.")
            validate_public_domain(domain)
            running_chats.add(chat_id)
            job_id = secrets.token_hex(8)
            db.create_job(job_id, chat_id, domain)
            await telegram_send(chat_id, "بدأ اختبار محدود: حتى 5 مستخدمين متزامنين لمدة 70 ثانية، مع انتظار عشوائي 6–70 ثانية بين الطلبات. سأرسل التقرير بعد الانتهاء.")
            asyncio.create_task(run_and_report(job_id, chat_id, domain))
        except Exception as exc:
            await telegram_send(chat_id, str(exc))
    elif command == "/status":
        job = db.latest_job(chat_id)
        await telegram_send(chat_id, "لا توجد اختبارات سابقة." if not job else
            f"آخر اختبار: {job['domain']}\nالحالة: {job['status']}\n{job['report']}")
    else:
        await telegram_send(chat_id, "أمر غير معروف. أرسل /start.")

async def run_and_report(job_id: str, chat_id: int, domain: str):
    try:
        validate_public_domain(domain)
        code, report = await run_test(f"https://{domain}/")
        db.finish_job(job_id, "completed" if code == 0 else "failed", report)
        await telegram_send(chat_id, f"نتيجة {domain}: {'نجح' if code == 0 else 'فشل'}\n\n{report}")
    except Exception as exc:
        db.finish_job(job_id, "failed", str(exc))
        await telegram_send(chat_id, f"فشل الاختبار: {exc}")
    finally:
        running_chats.discard(chat_id)

@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    if settings.telegram_bot_token and settings.webhook_secret and settings.public_base_url:
        webhook = settings.public_base_url.rstrip("/") + "/telegram/" + quote(settings.webhook_secret, safe="")
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(
                f"https://api.telegram.org/bot{settings.telegram_bot_token}/setWebhook",
                json={"url": webhook, "secret_token": settings.webhook_secret}
            )
            response.raise_for_status()
    yield

app = FastAPI(title="Site Stress Tester", lifespan=lifespan)

@app.get("/health")
async def health():
    return {"ok": True, "service": "site-stress-tester"}

@app.post("/telegram/{secret}")
async def telegram_webhook(secret: str, request: Request,
                           x_telegram_bot_api_secret_token: str | None = Header(default=None)):
    if not settings.webhook_secret or not secrets.compare_digest(secret, settings.webhook_secret):
        raise HTTPException(status_code=404)
    if not x_telegram_bot_api_secret_token or not secrets.compare_digest(
        x_telegram_bot_api_secret_token, settings.webhook_secret
    ):
        raise HTTPException(status_code=403)
    asyncio.create_task(handle_update(await request.json()))
    return {"ok": True}
