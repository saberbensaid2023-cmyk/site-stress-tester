import asyncio
import random
import statistics
import time
from collections import Counter

import httpx

# Conservative diagnostic profile. Do not raise these limits without approval
# from the hosting provider and a staged test plan.
VIRTUAL_USERS = 5
DURATION_SECONDS = 70
THINK_TIME_MIN_SECONDS = 6
THINK_TIME_MAX_SECONDS = 70
REQUEST_TIMEOUT_SECONDS = 10
STOP_STATUSES = {403, 429}


async def run_test(url: str) -> tuple[int, str]:
    """Run a small, direct homepage check and stop on access/rate-limit errors."""
    latencies: list[float] = []
    status_codes: Counter[int] = Counter()
    failures = 0
    stop_event = asyncio.Event()
    stop_reason = "انتهت المدة المحددة"
    deadline = time.monotonic() + DURATION_SECONDS

    async with httpx.AsyncClient(
        follow_redirects=False,
        timeout=REQUEST_TIMEOUT_SECONDS,
        headers={"User-Agent": "SiteStressTester/1.1 (limited authorized diagnostic)"},
    ) as client:

        async def virtual_user() -> None:
            nonlocal failures, stop_reason
            while time.monotonic() < deadline and not stop_event.is_set():
                started = time.monotonic()
                try:
                    response = await client.get(url)
                    latencies.append((time.monotonic() - started) * 1000)
                    status_codes[response.status_code] += 1
                    if response.status_code in STOP_STATUSES:
                        failures += 1
                        stop_reason = f"أوقف الاختبار لأن الموقع أعاد HTTP {response.status_code}"
                        stop_event.set()
                    elif response.status_code >= 500:
                        failures += 1
                        stop_reason = f"أوقف الاختبار بسبب خطأ خادم HTTP {response.status_code}"
                        stop_event.set()
                    elif not 200 <= response.status_code < 400:
                        failures += 1
                except (httpx.HTTPError, asyncio.TimeoutError):
                    latencies.append((time.monotonic() - started) * 1000)
                    failures += 1

                remaining = deadline - time.monotonic()
                if remaining <= 0 or stop_event.is_set():
                    break
                try:
                    await asyncio.wait_for(
                        stop_event.wait(),
                        timeout=random.uniform(THINK_TIME_MIN_SECONDS, THINK_TIME_MAX_SECONDS),
                    )
                except asyncio.TimeoutError:
                    pass

        await asyncio.gather(*(virtual_user() for _ in range(VIRTUAL_USERS)))

    ordered = sorted(latencies)
    average = statistics.fmean(ordered) if ordered else 0.0
    p95_index = max(0, int(len(ordered) * 0.95 + 0.999) - 1) if ordered else 0
    p95 = ordered[p95_index] if ordered else 0.0
    requests = len(latencies)
    failure_rate = (failures / requests * 100) if requests else 0.0
    status_summary = ", ".join(
        f"{code}: {count}" for code, count in sorted(status_codes.items())
    ) or "لا توجد استجابات HTTP"
    report = (
        f"عدد الطلبات: {requests}\n"
        f"متوسط الاستجابة: {average:.0f} ms\n"
        f"P95: {p95:.0f} ms\n"
        f"نسبة الفشل: {failure_rate:.1f}%\n"
        f"رموز HTTP: {status_summary}\n"
        f"أقصى تزامن: {VIRTUAL_USERS} طلبات\n"
        f"المدة القصوى: {DURATION_SECONDS} ثانية\n"
        f"سبب الإنهاء: {stop_reason}\n"
        "هذا اختبار HTTP محدود، وليس جلسات متصفح أو زيارات أو نقرات إعلانية."
    )
    return (1 if failures else 0), report
