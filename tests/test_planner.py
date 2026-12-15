import pytest

from app.planner import build_plan


@pytest.mark.parametrize(
    ("total", "hours", "expected_rate"),
    [(50_000, 24, "0.579"), (100_000, 24, "1.157")],
)
def test_plan_calculates_average_http_rate(total, hours, expected_rate):
    result = build_plan(total, hours)
    assert expected_rate in result
    assert "لا يتم إرسال أي طلبات" in result or "لم يتم إرسال أي طلبات" in result


@pytest.mark.parametrize(("total", "hours"), [(0, 24), (100_001, 24), (100, 0), (100, 25)])
def test_plan_rejects_out_of_range_values(total, hours):
    with pytest.raises(ValueError):
        build_plan(total, hours)
