from pathlib import Path


def test_android_requirements_are_lightweight():
    requirements = Path("requirements-android.txt").read_text(encoding="utf-8").lower()
    assert "httpx==" in requirements
    assert "dnspython==" in requirements
    assert "fastapi" not in requirements
    assert "pydantic" not in requirements


def test_android_polling_uses_phone_bot_without_main_app():
    source = Path("app/polling.py").read_text(encoding="utf-8")
    assert "from .phone_bot import handle_update" in source
    assert "from .main import" not in source


def test_android_bot_does_not_automate_ad_clicks_or_proxies():
    source = Path("app/phone_bot.py").read_text(encoding="utf-8").lower()
    assert ".click(" not in source
    assert "proxy" not in source
