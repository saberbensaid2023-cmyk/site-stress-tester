import asyncio
import json
import os
import tempfile
from pathlib import Path
from .config import settings

SCRIPT = r"""
import http from 'k6/http';
import { check } from 'k6';
export const options = {
  scenarios: { homepage_check: {
    executor: 'constant-arrival-rate', rate: 1, timeUnit: '1s',
    duration: '60s', preAllocatedVUs: 2, maxVUs: 5,
  }},
  discardResponseBodies: true,
  thresholds: { http_req_failed: ['rate<0.05'], http_req_duration: ['p(95)<3000'] },
};
export default function () {
  const response = http.get(__ENV.TARGET_URL, { redirects: 0, timeout: '10s' });
  check(response, { 'HTTP response received': (r) => r.status > 0 });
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
                report = (f"عدد الطلبات: {req.get('count', 'غير متاح')}\n"
                          f"متوسط الاستجابة: {dur.get('avg', 0):.0f} ms\n"
                          f"P95: {dur.get('p(95)', 0):.0f} ms\n"
                          f"نسبة الفشل: {fail.get('rate', 0)*100:.1f}%\n\n" + report)
            except Exception:
                pass
        return proc.returncode or 0, report[-3500:]
