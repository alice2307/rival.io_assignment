"""
tests/test_function.py

Basic tests for the main analyze_api_logs function.
Run them with:  pytest
"""
import os
import sys

# Add project root to Python path so `import function` works
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from function import analyze_api_logs
import json
from pathlib import Path

def test_single_valid_log_summary():
    logs = [{
        "timestamp": "2025-01-15T10:00:00Z",
        "endpoint": "/api/x",
        "method": "GET",
        "response_time_ms": 100,
        "status_code": 200,
        "user_id": "u1",
        "response_size_bytes": 500,
    }]

    result = analyze_api_logs(logs)

    assert result["summary"]["total_requests"] == 1
    assert result["summary"]["avg_response_time_ms"] == 100
    assert result["summary"]["error_rate_percentage"] == 0.0
    assert result["endpoint_stats"][0]["endpoint"] == "/api/x"


def test_error_rate_computation():
    logs = [
        {
            "timestamp": "2025-01-15T10:00:00Z",
            "endpoint": "/api/x",
            "method": "GET",
            "response_time_ms": 100,
            "status_code": 500,
            "user_id": "u1",
            "response_size_bytes": 400,
        },
        {
            "timestamp": "2025-01-15T10:00:01Z",
            "endpoint": "/api/x",
            "method": "GET",
            "response_time_ms": 120,
            "status_code": 200,
            "user_id": "u2",
            "response_size_bytes": 600,
        },
    ]

    result = analyze_api_logs(logs)
    # 1 error out of 2 -> 50%
    assert result["summary"]["error_rate_percentage"] == 50.0


def test_cost_analysis_present_and_positive():
    logs = [{
        "timestamp": "2025-01-15T10:00:00Z",
        "endpoint": "/api/x",
        "method": "GET",
        "response_time_ms": 200,
        "status_code": 200,
        "user_id": "u1",
        "response_size_bytes": 800,
    }]

    result = analyze_api_logs(logs)
    cost = result["cost_analysis"]
    assert "total_cost_usd" in cost
    assert cost["total_cost_usd"] > 0
    assert cost["cost_breakdown"]["execution_costs"] > 0


def test_caching_opportunity_triggers_for_ideal_endpoint():
    # 110 successful fast GETs on same endpoint
    logs = []
    for i in range(110):
        logs.append({
            "timestamp": f"2025-01-15T10:00:{i%60:02d}Z",
            "endpoint": "/api/users",
            "method": "GET",
            "response_time_ms": 260,
            "status_code": 200,
            "user_id": f"user{i}",
            "response_size_bytes": 900,
        })

    result = analyze_api_logs(logs)

    # At least one caching opportunity should be detected
    assert len(result["caching_opportunities"]) >= 1
    co = result["caching_opportunities"][0]
    assert co["endpoint"] == "/api/users"
    assert co["current_requests"] >= 100


def load_sample(name: str):
    """Helper to load a JSON sample from tests/test_data."""
    path = Path("tests/test_data") / name
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def test_sample_small_has_summary():
    logs = load_sample("sample_small.json")
    result = analyze_api_logs(logs)

    assert "summary" in result
    assert result["summary"]["total_requests"] > 0
    assert isinstance(result["endpoint_stats"], list)


def test_endpoint_stats_not_empty_for_small_sample():
    logs = load_sample("sample_small.json")
    result = analyze_api_logs(logs)

    assert len(result["endpoint_stats"]) >= 1
    # Ensure each endpoint stat has required keys
    first = result["endpoint_stats"][0]
    for key in [
        "endpoint",
        "request_count",
        "avg_response_time_ms",
        "slowest_request_ms",
        "fastest_request_ms",
        "error_count",
        "most_common_status",
    ]:
        assert key in first