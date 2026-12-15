import ipaddress
import re
import socket

DOMAIN_RE = re.compile(r"^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")

def normalize_domain(value: str) -> str:
    raw = value.strip().lower().rstrip(".")
    if raw.startswith("https://"):
        raw = raw[8:]
    if raw.startswith("http://") or any(c in raw for c in "/?#@:") or not DOMAIN_RE.fullmatch(raw):
        raise ValueError("أرسل اسم النطاق فقط، مثل example.com، دون مسار أو منفذ.")
    return raw

def validate_public_domain(domain: str) -> None:
    try:
        records = socket.getaddrinfo(domain, 443, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise ValueError("تعذر العثور على عنوان عام لهذا النطاق.") from exc
    addresses = {ipaddress.ip_address(item[4][0]) for item in records}
    if not addresses or any(not ip.is_global for ip in addresses):
        raise ValueError("النطاق لا يشير حصرياً إلى عناوين IP عامة.")
