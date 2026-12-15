import asyncio
import random
import statistics
import time

import httpx

VIRTUAL_USERS = 5
DURATION_SECONDS = 70
THINK_TIME_MIN_SECONDS = 6
THINK_TIME_MAX_SECONDS = 70
REQUEST_TIMEOUT_SECONDS = 10


async def run_test(url: str) -> tuple[int, str]:
    """Run a small, bounded homepage test against a verified domain."""
    latencies: list[float] = []
    requests = 0
    failures = 0
    deadline = time.monotonic() + DURATION_SECONDS

    async with httpx.AsyncClient(
        follow_redirects=False,
        timeout=REQUEST_TIMEOUT_SECONDS,
        headers={"User-Agent": "SiteStressTester/1.0 (authorized performance test)"},
    ) as client:
        async def virtual_user() -> None:
            nonlocal requests, failures
            while time.monotonic() < deadline:
                started = time.monotonic()
                try:
                    response = await client.get(url)
                    elapsed_ms = (time.monotonic() - started) * 1000
                    latencies.append(elapsed_ms)
                    requests += 1
                    if not 200 <= response.status_code < 400:
                        failures += 1
                except (httpx.HTTPError, asyncio.TimeoutError):
                    latencies.append((time.monotonic() - started) * 1000)
                    requests += 1
                    failures += 1

                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                await asyncio.sleep(min(
                    random.uniform(THINK_TIME_MIN_SECONDS, THINK_TIME_MAX_SECONDS),
                    remaining,
                ))

        await asyncio.gather(*(virtual_user() for _ in range(VIRTUAL_USERS)))

    ordered = sorted(latencies)
    average = statistics.fmean(ordered) if ordered else 0.0
    p95_index = max(0, int(len(ordered) * 0.95 + 0.999) - 1) if ordered else 0
    p95 = ordered[p95_index] if ordered else 0.0
    failure_rate = (failures / requests * 100) if requests else 0.0
    report = (
        f"عدد الطلبات: {requests}\n"
        f"متوسط الاستجابة: {average:.0f} ms\n"
        f"P95: {p95:.0f} ms\n"
        f"نسبة الفشل: {failure_rate:.1f}%\n"
        f"الحد الأقصى للتزامن: {VIRTUAL_USERS} مستخدمين\n"
        f"مدة الاختبار: {DURATION_SECONDS} ثانية\n"
        f"فاصل الانتظار بين الطلبات: {THINK_TIME_MIN_SECONDS}–{THINK_TIME_MAX_SECONDS} ثانية.\n"
        "هذا اختبار تحميل محدود، وليس زيارات أو نقرات إعلانية مصطنعة."
    )
    return (1 if failures else 0), report
