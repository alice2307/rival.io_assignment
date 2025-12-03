import time
import json
from pathlib import Path
from function import analyze_api_logs

def test_large_dataset_performance():
    # Load the large dataset
    path = Path("tests/test_data/sample_large.json")

    with open(path, "r", encoding="utf-8") as f:
        logs = json.load(f)

    start = time.time()
    result = analyze_api_logs(logs)
    end = time.time()

    # Ensure total runtime < 2 seconds
    assert (end - start) < 2.0, f"Performance test failed: took {end - start:.2f}s"

    # Ensure function processed all logs
    assert result["summary"]["total_requests"] >= 10000