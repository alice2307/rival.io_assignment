"""
utils.py

Helper functions for parsing timestamps, classifying severities,
and basic validations. They keep function.py clean and easy to read.
"""

from datetime import datetime
from typing import Optional, Any

from config import (
    PERFORMANCE_THRESHOLDS,
    ERROR_THRESHOLDS,
    MEMORY_COST_BRACKETS,
)



def parse_timestamp(ts: Any) -> Optional[datetime]:
    """
    Safely convert a timestamp string into a datetime object.
    Returns None if the timestamp is invalid.

    The logs are expected to be ISO strings, e.g. "2025-01-15T10:30:00Z".
    """
    if ts is None:
        return None

    ts_str = str(ts)

    try:
        # Handle ISO 8601 timestamp format variations
        # Many APIs use a trailing "Z" to denote UTC (Zulu time)
        # Python's datetime.fromisoformat() doesn't accept "Z" directly,
        # but understands "+00:00" (UTC offset notation)
        # So we normalize "Z" to "+00:00" for compatibility
        if ts_str.endswith("Z"):
            ts_str = ts_str[:-1] + "+00:00"  # Replace "Z" with "+00:00"
        return datetime.fromisoformat(ts_str)
    except Exception:
        # Catch all exceptions (ValueError, TypeError, etc.) and return None
        # This ensures invalid timestamps don't crash the analysis
        return None


def is_error_status(status_code: int) -> bool:
    """Return True if the status code is an error (HTTP 4xx or 5xx)."""
    return status_code >= 400


def to_float(value: Any) -> Optional[float]:
    """Try to convert a value to float. Return None if it fails."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def to_int(value: Any) -> Optional[int]:
    """Try to convert a value to int. Return None if it fails."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return None

def get_memory_cost(response_size_bytes: Any) -> float:
    """
    Compute memory cost for a single request based on its response size.

    Uses MEMORY_COST_BRACKETS from config.py.
    If size is missing or invalid, treat as 0 bytes (cheapest bracket).
    """
    # Safely convert to integer, handling None, strings, floats, etc.
    size = to_int(response_size_bytes)
    # Normalize invalid/negative sizes to 0 (cheapest tier)
    # Negative sizes are invalid data, None indicates missing data
    if size is None or size < 0:
        size = 0

    # Iterate through cost brackets in order (smallest to largest)
    # Each bracket is (max_bytes, cost) where max_bytes is the upper bound
    # The first bracket where size <= max_bytes applies
    # Example: 512 bytes matches first bracket (<=1024), 2048 bytes matches second (<=10240)
    for max_bytes, cost in MEMORY_COST_BRACKETS:
        # None max_bytes means "unbounded" (catch-all for largest tier)
        # This bracket matches any size that didn't match previous brackets
        if max_bytes is None or size <= max_bytes:
            return cost

    # Fallback (should never hit because of None bracket in config)
    # This is defensive programming in case config is misconfigured
    return 0.0



def get_perf_severity(avg_ms: float) -> str:
    """
    Map average response time to severity based on PERFORMANCE_THRESHOLDS.
    
    Uses cascading if-statements to check thresholds from highest to lowest.
    First matching threshold determines severity (most severe wins).
    """
    # Check thresholds in descending order (critical -> high -> medium)
    # This ensures the most severe classification is returned
    if avg_ms > PERFORMANCE_THRESHOLDS["critical"]:
        return "critical"  # >2000ms: severe performance problem
    if avg_ms > PERFORMANCE_THRESHOLDS["high"]:
        return "high"  # >1000ms: significant performance issue
    if avg_ms > PERFORMANCE_THRESHOLDS["medium"]:
        return "medium"  # >500ms: moderate performance concern
    return "none"  # <=500ms: acceptable performance


def get_error_severity(rate_percentage: float) -> str:
    """
    Map error rate (percentage) to severity based on ERROR_THRESHOLDS.
    
    Uses cascading if-statements to check thresholds from highest to lowest.
    First matching threshold determines severity (most severe wins).
    """
    # Check thresholds in descending order (critical -> high -> medium)
    # This ensures the most severe classification is returned
    if rate_percentage > ERROR_THRESHOLDS["critical"]:
        return "critical"  # >15%: severe reliability problem
    if rate_percentage > ERROR_THRESHOLDS["high"]:
        return "high"  # >10%: significant reliability issue
    if rate_percentage > ERROR_THRESHOLDS["medium"]:
        return "medium"  # >5%: moderate reliability concern
    return "none"  # <=5%: acceptable error rate