from app import loadtest


def test_profile_is_strictly_bounded():
    assert loadtest.VIRTUAL_USERS == 5
    assert loadtest.DURATION_SECONDS == 70
    assert loadtest.REQUEST_TIMEOUT_SECONDS == 10


def test_think_time_is_six_to_seventy_seconds():
    assert loadtest.THINK_TIME_MIN_SECONDS == 6
    assert loadtest.THINK_TIME_MAX_SECONDS == 70


def test_no_ad_click_or_proxy_rotation_code():
    source = open("app/loadtest.py", encoding="utf-8").read()
    assert ".click(" not in source
    assert "proxy" not in source.lower()
    assert "follow_redirects=False" in source
