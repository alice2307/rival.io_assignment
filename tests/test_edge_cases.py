"""
tests/test_edge_cases.py

Covers special / edge cases such as empty lists, invalid timestamps,
missing fields, and negative values.
"""
import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from function import analyze_api_logs


def test_empty_log_list():
    result = analyze_api_logs([])
    assert result["summary"]["total_requests"] == 0
    assert result["summary"]["avg_response_time_ms"] == 0.0


def test_invalid_timestamp_is_skipped():
    logs = [
        {
            "timestamp": "not-a-real-time",
            "endpoint": "/api/users",
            "method": "GET",
            "response_time_ms": 100,
            "status_code": 200,
        }
    ]
    result = analyze_api_logs(logs)
    # log is skipped, so no valid requests
    assert result["summary"]["total_requests"] == 0


def test_negative_response_time_is_skipped():
    logs = [
        {
            "timestamp": "2025-01-15T10:30:00Z",
            "endpoint": "/api/users",
            "method": "GET",
            "response_time_ms": -50,
            "status_code": 200,
        }
    ]
    result = analyze_api_logs(logs)
    assert result["summary"]["total_requests"] == 0

def test_malformed_invalid_types_are_skipped():
    logs = [
        {
            "timestamp": "2025-01-15T10:00:00Z",
            "endpoint": "/api/users",
            "method": "GET",
            "response_time_ms": "abc",   # invalid type
            "status_code": "OK",         # invalid type
            "response_size_bytes": "xyz" # invalid type
        }
    ]

    result = analyze_api_logs(logs)
    assert result["summary"]["total_requests"] == 0


def test_missing_required_field_is_skipped():
    logs = [
        {
            # "timestamp" is missing
            "endpoint": "/api/users",
            "method": "GET",
            "response_time_ms": 100,
            "status_code": 200,
        }
    ]
    result = analyze_api_logs(logs)
    assert result["summary"]["total_requests"] == 0