import asyncio
import time
from collections import Counter

import httpx

MAX_OPERATIONS = 100_000
MAX_HOURS = 24
REQUEST_TIMEOUT_SECONDS = 10
STOP_STATUSES = {403, 429}


async def run_scheduled_test(url: str, total: int, hours: int, stop_event: asyncio.Event):
    """Run one direct, paced HTTP GET per slot; never uses proxies or parallel workers."""
    if not 1 <= total <= MAX_OPERATIONS:
        raise ValueError(f"العدد يجب أن يكون بين 1 و{MAX_OPERATIONS}.")
    if not 1 <= hours <= MAX_HOURS:
        raise ValueError(f"المدة يجب أن تكون بين ساعة و{MAX_HOURS} ساعة.")

    interval = hours * 3600 / total
    started = time.monotonic()
    status_codes = Counter()
    latencies = []
    failures = 0
    stopped_because = "اكتمل العدد المطلوب"
    completed = 0

    async with httpx.AsyncClient(
        follow_redirects=False,
        timeout=REQUEST_TIMEOUT_SECONDS,
        headers={"User-Agent": "SiteStressTester/1.2 (authorized paced diagnostic)"},
    ) as client:
        for index in range(total):
            if stop_event.is_set():
                stopped_because = "أوقفه المستخدم"
                break

            slot = started + index * interval
            delay = slot - time.monotonic()
            if delay > 0:
                try:
                    await asyncio.wait_for(stop_event.wait(), timeout=delay)
                    stopped_because = "أوقفه المستخدم"
                    break
                except asyncio.TimeoutError:
                    pass

            if stop_event.is_set():
                stopped_because = "أوقفه المستخدم"
                break

            request_started = time.monotonic()
            try:
                response = await client.get(url)
                latencies.append((time.monotonic() - request_started) * 1000)
                status_codes[response.status_code] += 1
                completed += 1
                if response.status_code in STOP_STATUSES or response.status_code >= 500:
                    failures += 1
                    stopped_because = f"إيقاف آمن عند HTTP {response.status_code}"
                    break
                if not 200 <= response.status_code < 400:
                    failures += 1
            except (httpx.HTTPError, asyncio.TimeoutError) as exc:
                latencies.append((time.monotonic() - request_started) * 1000)
                failures += 1
                completed += 1
                stopped_because = f"إيقاف بعد خطأ اتصال: {type(exc).__name__}"
                break

    elapsed = time.monotonic() - started
    ordered = sorted(latencies)
    average = sum(ordered) / len(ordered) if ordered else 0.0
    p95 = ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))] if ordered else 0.0
    failure_rate = failures / completed * 100 if completed else 0.0
    statuses = ", ".join(f"{code}: {count}" for code, count in sorted(status_codes.items())) or "لا توجد"
    report = (
        f"الطلبات المنفذة: {completed:,} من {total:,}\n"
        f"المدة الفعلية: {elapsed / 3600:.2f} ساعة\n"
        f"متوسط الاستجابة: {average:.0f} ms\n"
        f"P95: {p95:.0f} ms\n"
        f"نسبة الفشل: {failure_rate:.1f}%\n"
        f"رموز HTTP: {statuses}\n"
        f"سبب الإنهاء: {stopped_because}\n"
        "اتصال مباشر واحد متدرج؛ لا بروكسيات ولا جلسات متصفح أو نقرات إعلانية."
    )
    return (1 if failures else 0), report
