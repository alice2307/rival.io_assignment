import json
from pathlib import Path
from function import analyze_api_logs

def test_integration_small():
    path = Path("tests/test_data/sample_small.json")
    logs = json.loads(path.read_text())
    result = analyze_api_logs(logs)
    assert "summary" in result
    assert "endpoint_stats" in result

def test_integration_large():
    path = Path("tests/test_data/sample_large.json")
    logs = json.loads(path.read_text())
    result = analyze_api_logs(logs)
    assert result["summary"]["total_requests"] >= 10000