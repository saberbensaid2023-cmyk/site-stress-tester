import asyncio
import json
import os
import tempfile
from pathlib import Path
from .config import settings

# Intentionally conservative first-stage profile. This is not a distributed
# generator and must not be presented as high-volume capacity.
SCRIPT = r"""
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  vus: 5,
  duration: '70s',
  discardResponseBodies: true,
  thresholds: {
    http_req_failed: ['rate<0.05'],
    http_req_duration: ['p(95)<3000'],
  },
};

export default function () {
  const response = http.get(__ENV.TARGET_URL, {
    redirects: 0,
    timeout: '10s',
    tags: { scenario: 'verified-homepage-smoke-test' },
  });
  check(response, {
    'HTTP response received': (r) => r.status > 0,
    'server returned success': (r) => r.status >= 200 && r.status < 400,
  });
  // Simulated user think-time; not an ad click or ad impression generator.
  sleep(6 + Math.random() * 64);
}
"""

async def run_test(url: str) -> tuple[int, str]:
    with tempfile.TemporaryDirectory() as tmp:
        script, summary = Path(tmp) / "test.js", Path(tmp) / "summary.json"
        script.write_text(SCRIPT, encoding="utf-8")
        env = os.environ.copy()
        env["TARGET_URL"] = url
        proc = await asyncio.create_subprocess_exec(
            settings.k6_bin, "run", "--summary-export", str(summary), str(script),
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT, env=env
        )
        try:
            output, _ = await asyncio.wait_for(proc.communicate(), timeout=100)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.communicate()
            return 124, "انتهت مهلة الاختبار؛ أوقف النظام العملية."
        report = output.decode("utf-8", errors="replace")[-3000:]
        if summary.exists():
            try:
                metrics = json.loads(summary.read_text(encoding="utf-8")).get("metrics", {})
                req = metrics.get("http_reqs", {}).get("values", {})
                dur = metrics.get("http_req_duration", {}).get("values", {})
                fail = metrics.get("http_req_failed", {}).get("values", {})
                report = (
                    f"عدد الطلبات: {req.get('count', 'غير متاح')}\n"
                    f"متوسط الاستجابة: {dur.get('avg', 0):.0f} ms\n"
                    f"P95: {dur.get('p(95)', 0):.0f} ms\n"
                    f"نسبة الفشل: {fail.get('rate', 0)*100:.1f}%\n"
                    "الملف: اختبار محدود بحد أقصى 5 مستخدمين متزامنين، "
                    "ومهلة انتظار عشوائية 6–70 ثانية.\n\n" + report
                )
            except Exception:
                pass
        return proc.returncode or 0, report[-3500:]
