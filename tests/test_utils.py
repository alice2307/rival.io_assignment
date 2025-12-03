import pytest
from utils import (
    parse_timestamp,
    to_int,
    to_float,
    is_error_status,
    get_perf_severity,
    get_error_severity,
    get_memory_cost
)

### ---------- UNIT TESTS FOR UTILS ----------

def test_parse_timestamp_valid():
    ts = parse_timestamp("2025-01-15T10:00:00Z")
    assert ts is not None
    assert ts.year == 2025
    assert ts.hour == 10

def test_parse_timestamp_invalid():
    assert parse_timestamp("INVALID_TIME") is None
    assert parse_timestamp(None) is None


def test_to_int_valid():
    assert to_int("123") == 123
    assert to_int(50) == 50

def test_to_int_invalid():
    assert to_int("abc") is None
    assert to_int("") is None


def test_to_float_valid():
    assert to_float("25.5") == 25.5
    assert to_float(30) == 30.0

def test_to_float_invalid():
    assert to_float("hello") is None


def test_is_error_status():
    assert is_error_status(500) is True
    assert is_error_status(404) is True
    assert is_error_status(200) is False


def test_get_perf_severity():
    assert get_perf_severity(100) == "none"
    assert get_perf_severity(600) == "medium"
    assert get_perf_severity(1500) == "high"
    assert get_perf_severity(2500) == "critical"


def test_get_error_severity():
    assert get_error_severity(2) == "none"
    assert get_error_severity(7) == "medium"
    assert get_error_severity(12) == "high"
    assert get_error_severity(20) == "critical"


def test_get_memory_cost():
    assert get_memory_cost(500) == 0.00001
    assert get_memory_cost(2000) == 0.00005
    assert get_memory_cost(20000) == 0.0001