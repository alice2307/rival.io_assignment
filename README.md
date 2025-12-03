# API Log Analysis – Full Stack Developer Assignment

This project implements an end-to-end API log analysis engine capable of processing **10,000+ API logs**, detecting performance issues, computing serverless execution costs, identifying caching opportunities, and generating actionable insights.  
It is designed for interview demonstration and production-readiness.

---

## 🚀 Project Overview

The core of the project is `analyze_api_logs()`, which performs:

### **1. Core Analytics**
- Summary statistics  
- Per-endpoint response metrics  
- Error rate detection  
- Hourly traffic distribution  
- Top 5 users by request count  
- Performance issue classification  
  - Slow endpoints  
  - High error rate  

### **2. Advanced Features Implemented (Part 2)**
#### ✅ **Option A: Cost Estimation Engine**
Calculates:
- Request cost  
- Execution cost (per millisecond)  
- Memory cost (based on response size)  
- Cost breakdown per endpoint  
- Optimization potential  

#### ✅ **Option D: Caching Opportunity Analysis**
Identifies endpoints ideal for caching based on:
- >100 request volume  
- >80% GET requests  
- <2% error rate  
- Consistent low latency  

Outputs:
- Potential cache hit rate  
- Estimated cost savings  
- Recommended TTL  
- Confidence score  

### **3. Testing**
Includes:
- Unit tests  
- Edge-case tests  
- Integration tests  
- Performance tests (10k logs in <2s)  
- 90%+ coverage  

---

## ⚙️ Setup Instructions

### **1. Clone the repository**
```bash
git clone <repository_url>
cd <repository_folder>
```
---

### 2. Create and activate a virtual environment
#### Windows:
```bash
python -m venv venv
venv\Scripts\activate
```
#### macOS / Linux:
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```
## ▶️ How to Run the Function

#### Run the script with the sample dataset:
```bash
python function.py
```
#### You can replace the dataset by editing the path inside function.py:
#### python:
```bash
sample_path = Path("tests/test_data/sample_small.json")
```
#### To test with large dataset:
#### python:
```bash
sample_path = Path("tests/test_data/sample_large.json")
```

## 🧪 How to Run Tests

#### Run all tests:
```bash
pytest
```
### Run tests with coverage:
```bash
pytest --cov=function --cov=utils --cov-report=term-missing
```
Expected:
- 20+ tests passing
- ~90% coverage

## ⏱️ Time & Space Complexity
### Time Complexity: O(n)
- Each log entry is processed exactly once.
- All aggregations use dictionaries, counters, or simple math.
- Suitable for 1M+ records (linear scale).

## Space Complexity: O(E + U + H)
### Where:
- E = number of unique endpoints
- U = number of unique users
- H = number of hours in data range
#### Memory grows only with unique categories, not with total logs. Ideal for high-volume analytics.

## 📂 Repository Structure
````
assignment/
│
├── function.py                # Main analysis function
├── utils.py                   # Helper utilities
├── config.py                  # Constants & thresholds
│
├── tests/
│   ├── test_utils.py
│   ├── test_function.py
│   ├── test_unit_function.py
│   ├── test_edge_cases.py
│   ├── test_integration.py
│   ├── test_performance.py
│   └── test_data/
│       ├── sample_small.json
│       ├── sample_large.json
│
└── README.md
└── DESIGN.md
````

## 🧑‍💻 Author
### Alish Gupta
### Full Stack Developer | Python | React | APIs | Cloud