# DESIGN.md

This document explains the design decisions, trade-offs, and thought process behind my implementation of the API Log Analysis assignment.  
I have written this in a beginner-friendly and honest way so the reviewer can understand how I approached the problem step by step.

---

# 1. Advanced Features Chosen (and Why)

From the four optional advanced features, I implemented:

## ✅ Option A: Cost Estimation Engine  
## ✅ Option D: Caching Opportunity Analysis

### Why I chose Option A (Cost Estimation):
- It was the most straightforward to implement mathematically.  
- Serverless billing is based on request cost, execution time, and memory, which fits naturally into the log-processing pipeline.  
- The logic is easy because it’s basically:
  - cost_per_request  
  - cost_per_ms_execution  
  - cost_per_memory_tier  
- It produces useful insights and shows understanding of cloud cost optimization.

### Why I chose Option D (Caching Opportunities):
- This feature uses real-world backend engineering reasoning.  
- It is also easy to interpret:
  - many GET requests → cacheable  
  - low error rate → stable endpoint  
  - consistent latency → predictable performance  
- It complements Option A because caching directly affects cost savings.
- The logic feels natural for someone with a full-stack/dev background (instead of heavy ML or anomaly detection math).

### Why I didn’t choose the other two:
- **Anomaly Detection** would require more statistical modeling and time-window buffering.
- **Rate Limiting Analysis** is also valid, but it introduces more rules and configurations, and explaining it takes longer.

I chose the two that:
✔ are meaningful  
✔ easy to implement  
✔ match real production backend scenarios  
✔ fit smoothly into my existing data model  

---

# 2. Trade-offs Made in Implementation

## 2.1 Single-pass O(n) processing
I designed everything to run in one loop over the logs.  
**Trade-off:**  
- Very fast and scalable, but some statistics could be more accurate with multi-pass analysis.  
- I chose performance > perfect accuracy because the assignment required 10k+ logs and even 1M+ scalability.

## 2.2 Simple heuristics for caching
The rules for caching are intentionally simple:
- >100 requests  
- >80% GET  
- <2% error rate  
- response time consistency  

**Trade-off:**  
- Real systems might look at more factors (payload type, TTL profiles, cache invalidation patterns).  
- I used clear and predictable rules that are easy to work out.

## 2.3 Cost model is simplified
The cost model uses fixed numbers:
- $0.0001 per request  
- $0.000002 per ms execution  
- memory tiers  

**Trade-off:**  
- Real serverless providers have more detailed pricing.
- But this simplified model is perfect for demonstrating the concept.

## 2.4 Performance issues based on average response time
I used:
- avg_rt > 500ms → medium  
- avg_rt > 1000ms → high  
- avg_rt > 2000ms → critical  

**Trade-off:**  
- Averages hide outliers (median or P95 would be better in real systems).
- But average keeps the implementation simple.

---

# 3. Scaling Strategy for 1 Million+ Logs

If I had to scale this to **1,000,000+ logs**:

### ✔ Keep same O(n) design  
The current O(n) approach already scales linearly.  
For a million logs it would still be fast.

### ✔ Use streaming rather than loading whole JSON  
For extremely large files, I would:
- read logs line by line  
- process them incrementally  
- avoid loading entire JSON into memory  

This reduces RAM usage drastically.


---

# 4. What I Would Improve With More Time

If I had additional time, I would enhance the project with:


### ⭐ 1. More detailed performance metrics  
Such as:
- P95 latency  
- P99 latency  
- request size distributions  

### ⭐ 2. Visualization dashboard  
Create a small Flask/React dashboard to display:
- endpoint performance  
- cost over time  
- caching opportunities visually  

---

# 5. Approximate Time Spent

I tried to be honest and realistic with my effort:

| Task | Time Spent |
|------|------------|
| Reading assignment + planning | ~1 hour |
| Implementing core logic | ~3 hours |
| Implementing advanced features (A + D) | ~2 hours |
| Creating test files + debugging edge cases | ~1 hours |
| Writing README + DESIGN docs | ~30 mins |
| Total Time | **~7 hours** |

This includes learning, testing, debugging, and refining code.

---

# Final Notes

I approached the assignment with a focus on:
- clarity  
- maintainability  
- testability   
