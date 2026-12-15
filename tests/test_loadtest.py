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


def test_scheduled_runner_has_hard_caps_and_no_proxy():
    from app import scheduled_load
    assert scheduled_load.MAX_OPERATIONS == 100_000
    assert scheduled_load.MAX_HOURS == 24
    source = open("app/scheduled_load.py", encoding="utf-8").read().lower()
    assert "proxy" not in source
    assert "follow_redirects=false" in source
    assert "stop_statuses" in source


def test_scheduled_runner_rejects_out_of_range_plan():
    import asyncio
    from app.scheduled_load import run_scheduled_test

    async def check():
        event = asyncio.Event()
        try:
            await run_scheduled_test("https://example.com/", 100_001, 24, event)
        except ValueError:
            return
        raise AssertionError("Expected operation cap to be enforced")

    asyncio.run(check())
