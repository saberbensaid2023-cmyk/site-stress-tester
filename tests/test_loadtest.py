from app.loadtest import SCRIPT


def test_profile_is_bounded():
    assert "vus: 5" in SCRIPT
    assert "duration: '70s'" in SCRIPT


def test_random_think_time_is_six_to_seventy_seconds():
    assert "sleep(6 + Math.random() * 64)" in SCRIPT


def test_script_does_not_click_ads_or_follow_redirects():
    assert "redirects: 0" in SCRIPT
    assert "http.get(__ENV.TARGET_URL" in SCRIPT
    assert ".click(" not in SCRIPT
