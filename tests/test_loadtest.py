from app import loadtest


def test_profile_is_strictly_bounded():
    assert loadtest.VIRTUAL_USERS == 5
    assert loadtest.DURATION_SECONDS == 70
    assert loadtest.REQUEST_TIMEOUT_SECONDS == 10


def test_rate_limit_and_access_denials_stop_the_test():
    assert loadtest.STOP_STATUSES == {403, 429}


def test_no_ad_click_or_proxy_rotation_code():
    source = open("app/loadtest.py", encoding="utf-8").read()
    assert ".click(" not in source
    assert "proxy" not in source.lower()
    assert "follow_redirects=False" in source
    assert "stop_event.set()" in source
