"""
function.py

Main entry point for the assignment. Contains the analyze_api_logs function
which processes API call logs and returns analytics in the required format.
"""

from collections import defaultdict, Counter
from datetime import datetime
from typing import List, Dict, Any, Optional

from config import (
    REQUIRED_FIELDS,
    CACHE_SUGGESTION_MIN_REQUESTS,
    PERFORMANCE_THRESHOLDS,
    ERROR_THRESHOLDS,
    REQUEST_COST_PER_CALL,
    EXECUTION_COST_PER_MS,
)
from utils import (
    parse_timestamp,
    is_error_status,
    to_float,
    to_int,
    get_perf_severity,
    get_error_severity,
    get_memory_cost,
)



def analyze_api_logs(logs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Analyze a list of API log entries and generate detailed performance, cost, 
    and optimization insights.

    This function processes logs in **one pass (O(n))**, making it efficient 
    for large datasets (10,000+ entries). It supports:
      - Summary statistics (request count, avg response time, error rate)
      - Endpoint-level aggregation
      - Hourly traffic distribution
      - User activity ranking
      - Performance issue detection (slow endpoints, high error rate)
      - Cost estimation (request cost, execution cost, memory tier cost)
      - Caching opportunity analysis (based on GET ratio, frequency, consistency)

    Parameters
    ----------
    logs : List[Dict[str, Any]]
        A list where each element is a dictionary representing a single API call.
        Required fields:
            - timestamp (ISO 8601 string)
            - endpoint (string)
            - method (string)
            - response_time_ms (int/float)
            - status_code (int)
            - user_id (string)
            - response_size_bytes (int)

    Returns
    -------
    Dict[str, Any]
        A structured dictionary containing:
            - summary
            - endpoint_stats
            - performance_issues
            - recommendations
            - hourly_distribution
            - top_users_by_requests
            - cost_analysis
            - caching_opportunities
            - total_potential_savings

    Notes
    -----
    - Invalid entries (missing fields, invalid timestamps, non-numeric values, 
      negative response times) are safely skipped.
    - This function is designed for scalability and can be extended easily 
      to include more analytics (anomaly detection, rate limiting, etc.).
    """


    # -------- Basic validation --------
    if not isinstance(logs, list):
        raise ValueError("Input must be a list of log dictionaries")

    # -------- Global accumulators --------
    total_requests = 0
    total_response_time = 0.0
    total_error_count = 0
    total_memory_cost = 0.0


    first_ts: Optional[datetime] = None
    last_ts: Optional[datetime] = None

    # Per-hour and per-user aggregations
    hourly_counts = defaultdict(int)  # e.g. "10:00" -> count
    user_counts = defaultdict(int)    # e.g. "user_123" -> count

    # Per-endpoint data aggregated as we scan once over all logs
    endpoint_data: Dict[str, Dict[str, Any]] = {}

    # -------- Single pass over all logs (O(n)) --------
    # This single-pass approach aggregates all metrics simultaneously, avoiding
    # multiple iterations over the log data. Each log entry is processed once,
    # updating global counters, endpoint-specific stats, hourly distributions,
    # and user activity counts in parallel.
    for log in logs:
        # Skip non-dict entries
        # Defensive programming: handle malformed input gracefully rather than crashing
        if not isinstance(log, dict):
            continue

        # Skip entries missing required fields
        # Early validation: check all required fields exist before processing
        # This prevents KeyError exceptions and ensures data quality
        if any(field not in log for field in REQUIRED_FIELDS):
            continue

        # Parse and validate timestamp
        # Timestamp parsing can fail for various reasons (wrong format, None, etc.)
        # We skip invalid entries rather than failing the entire analysis
        ts = parse_timestamp(log.get("timestamp"))
        if ts is None:
            # invalid timestamp, ignore this log
            continue

        # Parse numeric fields with safe conversion
        # to_float/to_int return None on failure, allowing us to detect malformed data
        response_time = to_float(log.get("response_time_ms"))
        status_code = to_int(log.get("status_code"))
        # ---- Memory cost for this request (Option A) ----
        # Calculate memory tier cost based on response size brackets (0-1KB, 1-10KB, 10KB+)
        # This cost is accumulated both globally and per-endpoint for cost analysis
        mem_cost = get_memory_cost(log.get("response_size_bytes"))
        total_memory_cost += mem_cost

        # Validate that critical numeric fields were successfully parsed
        # None values indicate conversion failure (non-numeric strings, missing data)
        if response_time is None or status_code is None:
            # malformed numeric values
            continue

        # Ignore nonsense values (negative response times)
        # Negative response times are physically impossible and indicate data corruption
        if response_time < 0:
            continue

        # Extract other basic fields with safe string conversion
        # Using str() ensures we handle numeric endpoints/methods gracefully
        endpoint = str(log.get("endpoint"))
        method = str(log.get("method"))
        user_id = str(log.get("user_id", "unknown"))  # Default to "unknown" if missing

        # ---- Update global stats ----
        # These counters accumulate totals across all valid log entries
        total_requests += 1
        total_response_time += response_time  # Sum for later average calculation

        # Error detection: HTTP 4xx and 5xx status codes indicate failures
        if is_error_status(status_code):
            total_error_count += 1

        # Track time range boundaries
        # Initialize on first valid timestamp, then expand range as we encounter
        # earlier/later timestamps. This finds the actual span of the log data.
        if first_ts is None or ts < first_ts:
            first_ts = ts
        if last_ts is None or ts > last_ts:
            last_ts = ts

        # ---- Hourly distribution ----
        # Extract hour component (HH:00 format) for traffic pattern analysis
        # This helps identify peak usage hours and load distribution patterns
        hour_key = ts.strftime("%H:00")
        hourly_counts[hour_key] += 1

        # ---- Per-user counts ----
        # Track request volume per user for identifying heavy users or potential abuse
        user_counts[user_id] += 1

        # ---- Per-endpoint stats ----
        # Initialize endpoint-specific data structure on first encounter
        # We maintain running totals (sums) rather than storing all values, keeping
        # memory usage O(endpoints) instead of O(logs)
        if endpoint not in endpoint_data:
            endpoint_data[endpoint] = {
                "endpoint": endpoint,
                "request_count": 0,
                "sum_response_time": 0.0,  # Sum for average calculation
                "slowest_request_ms": None,  # Track extremes for variability analysis
                "fastest_request_ms": None,
                "error_count": 0,
                "status_counter": Counter(),  # Frequency distribution of status codes
                "methods": Counter(),  # Frequency distribution of HTTP methods
                "memory_cost_sum": 0.0,   # Accumulated memory cost for cost analysis
            }


        data = endpoint_data[endpoint]

        # Update running totals for this endpoint
        data["request_count"] += 1
        data["sum_response_time"] += response_time  # Sum for later: avg = sum / count
        data["memory_cost_sum"] += mem_cost  # Accumulate memory costs per endpoint


        # Track slowest / fastest requests
        # These extremes help identify performance variability and caching opportunities
        # (consistent response times suggest good cache candidates)
        if data["slowest_request_ms"] is None or response_time > data["slowest_request_ms"]:
            data["slowest_request_ms"] = response_time

        if data["fastest_request_ms"] is None or response_time < data["fastest_request_ms"]:
            data["fastest_request_ms"] = response_time

        # Error count per endpoint
        # Helps identify problematic endpoints that need attention
        if is_error_status(status_code):
            data["error_count"] += 1

        # Status code frequency and method frequency
        # Counter objects efficiently track frequency distributions
        # Used to find most common status codes and determine GET vs POST ratios
        data["status_counter"][status_code] += 1
        data["methods"][method] += 1

    # -------- Build summary section --------
    if total_requests == 0:
        avg_response_time = 0.0
        error_rate = 0.0
    else:
        avg_response_time = total_response_time / total_requests
        error_rate = (total_error_count / total_requests) * 100.0

    summary = {
        "total_requests": total_requests,
        "time_range": {
            "start": first_ts.isoformat() if first_ts else None,
            "end": last_ts.isoformat() if last_ts else None,
        },
        "avg_response_time_ms": round(avg_response_time, 2),
        "error_rate_percentage": round(error_rate, 2),
    }

    # -------- Build endpoint_stats and performance_issues --------
    # Transform aggregated endpoint data into summary statistics and identify
    # performance problems. This phase computes averages from running sums and
    # applies threshold-based severity classification.
    endpoint_stats = []
    performance_issues = []

    for endpoint, data in endpoint_data.items():
        request_count = data["request_count"]

        # Calculate averages from accumulated sums
        # Division by zero protection: check count > 0 before dividing
        if request_count > 0:
            avg_rt = data["sum_response_time"] / request_count  # Average response time
            error_rate_ep = (data["error_count"] / request_count) * 100.0  # Error percentage
        else:
            # Edge case: endpoint with no valid requests (shouldn't happen, but safe)
            avg_rt = 0.0
            error_rate_ep = 0.0

        # Most common status code (if any)
        # Counter.most_common(1) returns [(status_code, count)], we extract just the code
        # This helps identify the typical response pattern (200 OK, 404 Not Found, etc.)
        most_common_status = (
            data["status_counter"].most_common(1)[0][0]
            if data["status_counter"]
            else None
        )

        endpoint_stats.append({
            "endpoint": endpoint,
            "request_count": request_count,
            "avg_response_time_ms": round(avg_rt, 2),
            "slowest_request_ms": data["slowest_request_ms"],
            "fastest_request_ms": data["fastest_request_ms"],
            "error_count": data["error_count"],
            "most_common_status": most_common_status,
        })

        # ---- Performance issues for this endpoint ----
        # Classify performance severity using tiered thresholds (medium/high/critical)
        # Only endpoints exceeding thresholds are flagged as issues
        perf_severity = get_perf_severity(avg_rt)
        if perf_severity != "none":
            performance_issues.append({
                "type": "slow_endpoint",
                "endpoint": endpoint,
                "avg_response_time_ms": round(avg_rt, 2),
                "threshold_ms": PERFORMANCE_THRESHOLDS["medium"],  # Reference threshold
                "severity": perf_severity,
            })

        # Classify error rate severity using tiered thresholds
        # High error rates indicate reliability problems that need investigation
        error_severity = get_error_severity(error_rate_ep)
        if error_severity != "none":
            performance_issues.append({
                "type": "high_error_rate",
                "endpoint": endpoint,
                "error_rate_percentage": round(error_rate_ep, 2),
                "threshold_percentage": ERROR_THRESHOLDS["medium"],  # Reference threshold
                "severity": error_severity,
            })
                # -------- Cost analysis (Option A) --------
    # Calculate total costs using serverless pricing model:
    # - Request cost: fixed cost per API call
    # - Execution cost: proportional to total execution time (sum of all response times)
    # - Memory cost: tiered based on response sizes (already accumulated)
    total_request_costs = total_requests * REQUEST_COST_PER_CALL
    total_execution_costs = total_response_time * EXECUTION_COST_PER_MS

    cost_by_endpoint = []
    endpoint_cost_lookup = {}  # Lookup table for caching analysis (avoids recalculation)

    # Compute per-endpoint cost breakdown
    # Each endpoint's cost = (request_count * per_request_cost) + 
    #                        (total_execution_time * per_ms_cost) + 
    #                        (accumulated_memory_cost)
    for endpoint, data in endpoint_data.items():
        rc = data["request_count"]
        if rc == 0:
            continue  # Skip endpoints with no valid requests

        # Cost components for this endpoint
        ep_request_cost = rc * REQUEST_COST_PER_CALL  # Fixed cost per request
        ep_exec_cost = data["sum_response_time"] * EXECUTION_COST_PER_MS  # Time-based cost
        ep_memory_cost = data.get("memory_cost_sum", 0.0)  # Size-based tiered cost
        ep_total_cost = ep_request_cost + ep_exec_cost + ep_memory_cost

        entry = {
            "endpoint": endpoint,
            "total_cost": round(ep_total_cost, 4),
            "cost_per_request": round(ep_total_cost / rc, 6),  # Average cost per request
        }
        cost_by_endpoint.append(entry)
        endpoint_cost_lookup[endpoint] = entry  # Store for reuse in caching analysis

    # Sum all cost components for total infrastructure cost
    total_cost_usd = total_request_costs + total_execution_costs + total_memory_cost

    # Optimization potential estimation
    # Heuristic: endpoints with performance issues (slow or high error rate) have
    # optimization opportunities. We estimate 20% cost savings potential from
    # fixing these issues (e.g., code optimization, caching, error handling).
    # This is a conservative estimate - actual savings depend on root cause.
    issue_endpoints = {issue["endpoint"] for issue in performance_issues}
    optimization_potential = 0.0
    for ep_cost in cost_by_endpoint:
        if ep_cost["endpoint"] in issue_endpoints:
            optimization_potential += ep_cost["total_cost"] * 0.20

    cost_analysis = {
        "total_cost_usd": round(total_cost_usd, 4),
        "cost_breakdown": {
            "request_costs": round(total_request_costs, 4),
            "execution_costs": round(total_execution_costs, 4),
            "memory_costs": round(total_memory_cost, 4),
        },
        "cost_by_endpoint": cost_by_endpoint,
        "optimization_potential_usd": round(optimization_potential, 4),
    }



        # -------- Caching opportunities (Option D) --------
    # Identify endpoints that would benefit from caching based on multiple heuristics:
    # 1. High request volume (indicates cache would be frequently used)
    # 2. High GET ratio (GET requests are typically cacheable, POST/PUT/DELETE are not)
    # 3. Low error rate (caching error responses is usually not desirable)
    # 4. Consistent response times (suggests similar responses, good cache candidates)
    caching_opportunities = []
    total_requests_eliminated = 0
    total_cost_savings = 0.0
    total_perf_improvement_ms = 0.0

    for endpoint, data in endpoint_data.items():
        rc = data["request_count"]
        if rc == 0:
            continue  # Skip endpoints with no requests

        # Recompute endpoint-level metrics for caching analysis
        # These metrics help determine cache suitability
        avg_rt = data["sum_response_time"] / rc
        error_rate_ep = (data["error_count"] / rc) * 100.0 if rc > 0 else 0.0
        methods = data["methods"]
        get_count = methods.get("GET", 0)  # Count of GET requests (cacheable)
        get_ratio = get_count / rc if rc > 0 else 0.0  # Percentage of GET requests

        # Consistency check: measure response time variability
        # High variability (large gap between slowest and fastest) suggests:
        # - Different query parameters producing different results
        # - Dynamic content that changes frequently
        # - Poor cache hit potential
        # Low variability suggests similar requests produce similar responses (good for caching)
        slow = data["slowest_request_ms"]
        fast = data["fastest_request_ms"]
        if slow is None or fast is None:
            continue  # Need both extremes to calculate variability
        variability = slow - fast
        is_consistent = variability <= 500  # ms – tunable heuristic
        # 500ms threshold: if response times vary by more than 500ms, responses likely differ

        # Multi-criteria filtering for cache candidates
        # All conditions must be met for an endpoint to be recommended for caching:
        # - High request frequency (> 100): ensures cache would be frequently hit
        # - Majority GET (> 80%): GET requests are idempotent and cacheable
        # - Low error rate (< 2%): we don't want to cache error responses
        # - Consistent response patterns: suggests cacheable content
        if rc > 100 and get_ratio >= 0.8 and error_rate_ep < 2.0 and is_consistent:
            # Estimate potential cache hit rate as GET ratio in %
            # This assumes all GET requests could potentially be cached
            potential_cache_hit_rate = int(round(get_ratio * 100))

            # Conservative savings estimate: assume 90% cache hit rate on cacheable requests
            # Real-world cache hit rates vary (60-95%), but 90% is optimistic yet realistic
            # Formula: (total_requests * GET_ratio) * 0.9 = cacheable requests that hit cache
            potential_requests_saved = int(rc * potential_cache_hit_rate / 100 * 0.9)

            # Calculate cost savings using per-request cost from cost analysis
            # We reuse the precomputed cost_per_request to avoid recalculation
            ep_cost = endpoint_cost_lookup.get(endpoint)
            if ep_cost:
                cost_per_request = ep_cost["cost_per_request"]
            else:
                cost_per_request = 0.0  # Fallback if endpoint not in cost analysis

            # Total cost savings = requests eliminated * cost per request
            estimated_cost_savings = potential_requests_saved * cost_per_request

            # TTL (time to live) recommendation heuristic
            # Higher traffic endpoints can use longer TTLs (more requests = more cache hits)
            # Lower bound: 5 minutes (too short = cache thrashing)
            # Upper bound: 60 minutes (too long = stale data risk)
            # Formula: min(60, max(5, request_count // 100))
            # Example: 500 requests → 5 min TTL, 5000 requests → 50 min TTL, 10000+ → 60 min TTL
            recommended_ttl_minutes = min(60, max(5, rc // 100))

            # Confidence scoring for caching recommendation
            # High confidence: very high GET ratio (>90%) AND very low error rate (<1%)
            # Medium confidence: meets criteria but not exceptional
            # This helps prioritize which endpoints to cache first
            if get_ratio > 0.9 and error_rate_ep < 1.0:
                confidence = "high"
            else:
                confidence = "medium"

            caching_opportunities.append({
                "endpoint": endpoint,
                "potential_cache_hit_rate": potential_cache_hit_rate,
                "current_requests": rc,
                "potential_requests_saved": potential_requests_saved,
                "estimated_cost_savings_usd": round(estimated_cost_savings, 4),
                "recommended_ttl_minutes": recommended_ttl_minutes,
                "recommendation_confidence": confidence,
            })

            # Accumulate totals across all caching opportunities
            total_requests_eliminated += potential_requests_saved
            total_cost_savings += estimated_cost_savings
            # Performance improvement = requests saved * average response time per request
            # This estimates total time saved if all cache hits were instant
            total_perf_improvement_ms += potential_requests_saved * avg_rt

    total_potential_savings = {
        "requests_eliminated": total_requests_eliminated,
        "cost_savings_usd": round(total_cost_savings, 4),
        "performance_improvement_ms": int(total_perf_improvement_ms),
    }



    # -------- Recommendations (human-readable) --------
    # Generate actionable recommendations based on analysis results
    # These are prioritized suggestions for improving system performance and reducing costs
    recommendations = []

    # 1) Suggest caching for the highest-traffic endpoint
    # High-traffic endpoints benefit most from caching (more requests = more cache hits)
    # We prioritize the single highest-traffic endpoint to avoid overwhelming users
    if endpoint_data:
        # Sort endpoints by request count (descending) to find the busiest one
        endpoints_sorted_by_requests = sorted(
            endpoint_data.values(),
            key=lambda d: d["request_count"],
            reverse=True,
        )
        top_endpoint = endpoints_sorted_by_requests[0]
        # Only suggest if traffic exceeds minimum threshold (avoids noise from low-traffic endpoints)
        if top_endpoint["request_count"] >= CACHE_SUGGESTION_MIN_REQUESTS:
            recommendations.append(
                f"Consider caching for {top_endpoint['endpoint']} "
                f"({top_endpoint['request_count']} requests, high cache-hit potential)."
            )

    # 2) Recommendations based on performance issues
    # Generate specific recommendations for each detected performance problem
    # These help prioritize which issues to address first based on severity
    for issue in performance_issues:
        if issue["type"] == "slow_endpoint":
            # Slow endpoints need investigation: database queries, N+1 problems, inefficient algorithms
            recommendations.append(
                f"Investigate {issue['endpoint']} performance "
                f"(average {issue['avg_response_time_ms']}ms exceeds "
                f"{issue['threshold_ms']}ms threshold; severity: {issue['severity']})."
            )
        elif issue["type"] == "high_error_rate":
            # High error rates indicate reliability issues: bugs, validation problems, dependency failures
            recommendations.append(
                f"Alert: {issue['endpoint']} has "
                f"{issue['error_rate_percentage']}% error rate "
                f"(severity: {issue['severity']})."
            )

    # -------- Hourly distribution and top users --------
    hourly_distribution = dict(sorted(hourly_counts.items()))  # sorted by hour string

    top_users_by_requests = [
        {"user_id": user_id, "request_count": count}
        for user_id, count in sorted(
            user_counts.items(), key=lambda item: item[1], reverse=True
        )[:5]
    ]

    # -------- Final result --------
    result = {
        "summary": summary,
        "endpoint_stats": endpoint_stats,
        "performance_issues": performance_issues,
        "recommendations": recommendations,
        "hourly_distribution": hourly_distribution,
        "top_users_by_requests": top_users_by_requests,
        "cost_analysis": cost_analysis,                    # Option A
        "caching_opportunities": caching_opportunities,    # Option D
        "total_potential_savings": total_potential_savings,
    }

    return result



# Small manual run helper (useful for local debugging and demo)

if __name__ == "__main__":
    import json
    from pathlib import Path

    # Use the caching test sample file
    sample_path = Path("tests/test_data/sample_cache_test.json")

    if sample_path.exists():
        with open(sample_path, "r", encoding="utf-8") as f:
            sample_logs = json.load(f)

        result = analyze_api_logs(sample_logs)

        # Print output in exact insertion order
        print(json.dumps(result, indent=2))   # <<-- ORDER PRESERVED
    else:
        print("sample_cache_test.json not found. Please run scripts/generate_cache_test_data.py")