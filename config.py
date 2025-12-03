"""
config.py

Central place for configuration and thresholds used by the analyzer.
Keeping these here makes the code easier to tune and explain.
"""

# Performance thresholds in milliseconds (avg response time)
# Spec: >500 = medium, >1000 = high, >2000 = critical
PERFORMANCE_THRESHOLDS = {
    "medium": 500,
    "high": 1000,
    "critical": 2000,
}

# Error rate thresholds in percentage
# Spec: >5% = medium, >10% = high, >15% = critical
ERROR_THRESHOLDS = {
    "medium": 5.0,
    "high": 10.0,
    "critical": 15.0,
}

# Required fields for a log entry to be considered valid
REQUIRED_FIELDS = [
    "timestamp",
    "endpoint",
    "method",
    "response_time_ms",
    "status_code",
]

# Minimum number of requests for an endpoint
# before we suggest caching in recommendations
CACHE_SUGGESTION_MIN_REQUESTS = 300



# ----------------- Part 2: Cost Estimation (Option A) -----------------

# Cost model for serverless environment
REQUEST_COST_PER_CALL = 0.0001          # $ per request
EXECUTION_COST_PER_MS = 0.000002        # $ per millisecond of execution

# Memory cost brackets based on response_size_bytes
# 0–1 KB   -> $0.00001
# 1–10 KB  -> $0.00005
# 10 KB+   -> $0.0001
# Using bytes: 1KB = 1024, 10KB = 10 * 1024
MEMORY_COST_BRACKETS = [
    (1024, 0.00001),        # up to 1KB
    (10 * 1024, 0.00005),   # >1KB up to 10KB
    (None, 0.0001),         # >10KB
]