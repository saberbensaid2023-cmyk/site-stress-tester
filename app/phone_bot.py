import asyncio
import secrets

import dns.resolver

from . import db
from .config import settings
from .loadtest import run_test
from .security import normalize_domain, validate_public_domain

running_chats: set[int] = set()


async def telegram_send(client, chat_id: int, text: str) -> None:
    response = await client.post(
        f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage",
        json={"chat_id": chat_id, "text": text},
    )
    response.raise_for_status()


async def _run_and_report(client, job_id: str, chat_id: int, domain: str) -> None:
    try:
        validate_public_domain(domain)
        code, report = await run_test(f"https://{domain}/")
        db.finish_job(job_id, "completed" if code == 0 else "failed", report)
        await telegram_send(client, chat_id, f"نتيجة {domain}: {'نجح' if code == 0 else 'فشل'}\n\n{report}")
    except Exception as exc:
        db.finish_job(job_id, "failed", str(exc))
        await telegram_send(client, chat_id, f"فشل الاختبار: {exc}")
    finally:
        running_chats.discard(chat_id)


async def handle_update(update: dict, client) -> None:
    message = update.get("message") or update.get("edited_message")
    if not message or not message.get("text") or not message.get("chat"):
        return
    chat_id = int(message["chat"]["id"])
    parts = message["text"].strip().split()
    command = parts[0].split("@")[0].lower()

    if command == "/start":
        await telegram_send(client, chat_id,
            "بوت اختبار محدود للمواقع التي تملكها أو لديك إذن مكتوب لاختبارها.\n"
            "/verify example.com — إنشاء رمز DNS\n/confirm example.com — تأكيد الملكية\n"
            "/test example.com — اختبار محدود لمدة 70 ثانية\n/status — آخر نتيجة")
    elif command == "/verify" and len(parts) == 2:
        try:
            domain = normalize_domain(parts[1])
            validate_public_domain(domain)
            token = "site-stress-verification=" + secrets.token_urlsafe(24)
            db.save_challenge(chat_id, domain, token)
            await telegram_send(client, chat_id,
                f"أضف سجل TXT ثم نفّذ /confirm {domain}\nالاسم: _site-stress.{domain}\nالقيمة: {token}")
        except Exception as exc:
            await telegram_send(client, chat_id, str(exc))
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
            await telegram_send(client, chat_id, f"تم إثبات ملكية {domain}. استخدم /test {domain}.")
        except Exception as exc:
            await telegram_send(client, chat_id, str(exc))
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
            await telegram_send(client, chat_id,
                "بدأ اختبار محدود: حتى 5 مستخدمين متزامنين لمدة 70 ثانية، مع انتظار عشوائي 6–70 ثانية بين الطلبات.")
            asyncio.create_task(_run_and_report(client, job_id, chat_id, domain))
        except Exception as exc:
            await telegram_send(client, chat_id, str(exc))
    elif command == "/status":
        job = db.latest_job(chat_id)
        await telegram_send(client, chat_id, "لا توجد اختبارات سابقة." if not job else
            f"آخر اختبار: {job['domain']}\nالحالة: {job['status']}\n{job['report']}")
    else:
        await telegram_send(client, chat_id, "أمر غير معروف. أرسل /start.")
