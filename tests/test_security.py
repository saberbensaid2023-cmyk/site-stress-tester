import pytest
from app.security import normalize_domain

@pytest.mark.parametrize("value, expected", [
    ("Example.COM", "example.com"),
    ("https://example.com", "example.com"),
])
def test_normalize_valid(value, expected):
    assert normalize_domain(value) == expected

@pytest.mark.parametrize("value", [
    "http://example.com", "example.com/path", "example.com:8080",
    "localhost", "127.0.0.1", "example.com?x=1", ""
])
def test_reject_invalid(value):
    with pytest.raises(ValueError):
        normalize_domain(value)
