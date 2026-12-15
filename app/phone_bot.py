import asyncio
import secrets

from . import db
from .config import settings
from .loadtest import run_test
from .planner import build_plan
from .scheduled_load import MAX_HOURS, MAX_OPERATIONS, run_scheduled_test
from .security import normalize_domain, validate_public_domain

running_chats: set[int] = set()
scheduled_stops: dict[int, asyncio.Event] = {}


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
        await telegram_send(client, chat_id, f"نتيجة {domain}: {'نجح' if code == 0 else 'فشل'}\\n\\n{report}")
    except Exception as exc:
        db.finish_job(job_id, "failed", str(exc))
        await telegram_send(client, chat_id, f"فشل الاختبار: {exc}")
    finally:
        running_chats.discard(chat_id)


async def _run_scheduled_and_report(client, job_id: str, chat_id: int, domain: str, total: int, hours: int, stop_event: asyncio.Event) -> None:
    try:
        validate_public_domain(domain)
        code, report = await run_scheduled_test(f"https://{domain}/", total, hours, stop_event)
        db.finish_job(job_id, "completed" if code == 0 else "failed", report)
        await telegram_send(client, chat_id, f"نتيجة الاختبار المجدول على {domain}:\\n{report}")
    except Exception as exc:
        db.finish_job(job_id, "failed", str(exc))
        await telegram_send(client, chat_id, f"فشل الاختبار المجدول: {exc}")
    finally:
        running_chats.discard(chat_id)
        scheduled_stops.pop(chat_id, None)

async def handle_update(update: dict, client) -> None:
    message = update.get("message") or update.get("edited_message")
    if not message or not message.get("text") or not message.get("chat"):
        return
    chat_id = int(message["chat"]["id"])
    parts = message["text"].strip().split()
    command = parts[0].split("@")[0].lower()

    if command == "/start":
        await telegram_send(client, chat_id,
            "بوت اختبار محدود للمواقع التي تملكها أو لديك إذن مكتوب لاختبارها.\\n"
            "/authorize example.com — تأكيد أنك تملك الموقع أو لديك إذن باختباره\\n"
            "/test example.com — اختبار محدود لمدة 70 ثانية\\n"
            "/plan 50000 24 — حساب الخطة فقط\\n"
            "/testplan example.com 50000 24 — اختبار متدرج لنطاق مستضاف ذاتياً وبموافقة مزوده؛ ليس لـBlogger\\n"
            "/stop — إيقاف الاختبار المجدول\\n"
            "/status — آخر نتيجة")
    elif command == "/plan" and len(parts) == 3:
        try:
            total = int(parts[1])
            hours = int(parts[2])
            await telegram_send(client, chat_id, build_plan(total, hours))
        except (ValueError, TypeError) as exc:
            await telegram_send(client, chat_id, f"صيغة غير صحيحة. مثال: /plan 50000 24\\n{exc}")
    elif command == "/testplan" and len(parts) == 4:
        try:
            domain = normalize_domain(parts[1])
            total = int(parts[2])
            hours = int(parts[3])
            if not 1 <= total <= MAX_OPERATIONS:
                raise ValueError(f"العدد يجب أن يكون بين 1 و{MAX_OPERATIONS}.")
            if not 1 <= hours <= MAX_HOURS:
                raise ValueError(f"المدة يجب أن تكون بين ساعة و{MAX_HOURS} ساعة.")
            record = db.get_domain(chat_id, domain)
            if not record or not record["verified"]:
                raise ValueError("أكد الإذن أولاً باستخدام /authorize example.com.")
            if chat_id in running_chats or db.active_jobs():
                raise ValueError("يوجد اختبار جارٍ حالياً. انتظر حتى ينتهي.")
            if ".blogspot." in domain:
                raise ValueError("هذا النطاق مستضاف على Blogger. لا يمكن تشغيل اختبار مجدول كبير عليه من هذا البوت؛ استخدم /plan لحساب المعدل فقط، أو اختبر بيئة تجريبية تملك بنيتها التحتية وموافقة مزودها.")
            validate_public_domain(domain)
            running_chats.add(chat_id)
            stop_event = asyncio.Event()
            scheduled_stops[chat_id] = stop_event
            job_id = secrets.token_hex(8)
            db.create_job(job_id, chat_id, domain)
            interval = hours * 3600 / total
            await telegram_send(client, chat_id, f"بدأ الاختبار المتدرج: {total:,} طلب HTTP خلال {hours} ساعة، بمعدل طلب واحد كل {interval:.2f} ثانية تقريباً. اتصال مباشر واحد، دون بروكسيات. يتوقف عند 403 أو 429 أو أخطاء 5xx. أبقِ Termux مفتوحاً، واستخدم /stop للإيقاف.")
            asyncio.create_task(_run_scheduled_and_report(client, job_id, chat_id, domain, total, hours, stop_event))
        except Exception as exc:
            await telegram_send(client, chat_id, str(exc))
    elif command == "/stop":
        event = scheduled_stops.get(chat_id)
        if event:
            event.set()
            await telegram_send(client, chat_id, "تم طلب إيقاف الاختبار؛ انتظر تقرير الإنهاء.")
        else:
            await telegram_send(client, chat_id, "لا يوجد اختبار مجدول نشط لإيقافه.")
    elif command == "/authorize" and len(parts) == 2:
        try:
            domain = normalize_domain(parts[1])
            validate_public_domain(domain)
            db.save_challenge(chat_id, domain, "telegram-self-attestation")
            db.mark_verified(chat_id, domain)
            await telegram_send(client, chat_id,
                f"تم تسجيل إقرارك فقط بشأن الإذن للنطاق {domain}؛ هذا ليس تحققاً تقنياً من الملكية أو موافقة مزود الاستضافة. الاختبار محدود، ولا تستخدمه إلا ضمن إذن صريح.")
        except Exception as exc:
            await telegram_send(client, chat_id, str(exc))
    elif command == "/test" and len(parts) == 2:
        try:
            domain = normalize_domain(parts[1])
            record = db.get_domain(chat_id, domain)
            if not record or not record["verified"]:
                raise ValueError("أكد الإذن أولاً باستخدام /authorize example.com.")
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
            f"آخر اختبار: {job['domain']}\\nالحالة: {job['status']}\\n{job['report']}")
    else:
        await telegram_send(client, chat_id, "أمر غير معروف. أرسل /start.")
