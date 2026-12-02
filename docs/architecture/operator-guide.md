# Meridian Life Layer: Operator & Runbook Guide

## 1. System Prerequisites

- **Python**: 3.10+ (Placeflow) / 3.12 (Market Service & Life API)
- **Node.js**: v18.0+ / npm v9.0+
- **Database**:
  - MongoDB 7.0+ replica set `rs0` on `127.0.0.1:27017` (for Placeflow)
  - SQLite (default in local dev) or PostgreSQL (production) for Market Service and Life API
- **Virtual Environments**:
  - `placeflow/.venv`
  - `Scrapper/.venv`

---

## 2. Service Startup & Port Layout

The platform runs 4 decoupled services communicating via local network:

| Order | Service | Working Directory | Command | Target URL |
| :--- | :--- | :--- | :--- | :--- |
| **1** | Placeflow Django API | `meridian` | `placeflow\.venv\Scripts\python placeflow\manage.py runserver 127.0.0.1:8000` | `http://127.0.0.1:8000` |
| **2** | Market Service API | `Scrapper` | `uvicorn app.main:app --host 127.0.0.1 --port 8010` | `http://127.0.0.1:8010` |
| **3** | Meridian Life API | `meridian` | `uvicorn app.main:app --app-dir life/api --host 127.0.0.1 --port 8020` | `http://127.0.0.1:8020` |
| **4** | Meridian Life Web | `meridian` | `npm --prefix life/web run dev` | `http://localhost:5174` |

---

## 3. Automated Verification & Testing

### 3.1 Placeflow Integrity CI Guard
Ensures zero files in `placeflow/**` have been touched before any branch or pull request is merged:
```powershell
python life/scripts/check-placeflow-clean.py origin/main
```
Expected output:
```text
[PASS] Meridian Placeflow Boundary Guard: 0 files touched in placeflow/**.
All changes strictly contained in allowed prefixes: ['life/', 'docs/architecture/']
```

### 3.2 Life API Test Suite (Unit & Mock Integration)
Runs the complete 17-test suite validating ACL adapter, deterministic engine, and API routes:
```powershell
pytest life/api/tests
```
Expected output:
```text
======================== 17 passed in 2.02s ========================
```

### 3.3 Market Service Test Suite (Stress, Resilience & Characterization)
Runs the 21-test suite validating circuit breakers, dedup normalization, and skill enrichment:
```powershell
cd c:\Users\shive\projects\Scrapper
pytest tests
```
Expected output:
```text
======================== 21 passed in 5.04s ========================
```

### 3.4 Live Multi-Tier End-to-End Demo Script
Executes the live 10-stage integration across all active running daemons:
```powershell
python life/scripts/demo-e2e.py
```
Expected output:
```text
==================================================================
  ALL 10 VERIFICATION STAGES PASSED!
  Placeflow intact | Market Service live | Life Layer complete
==================================================================
```

---

## 4. Monitoring, Health Checks & Observability

### 4.1 Health Check Endpoints
- Market Service Liveness: `GET http://127.0.0.1:8010/api/v1/health/live`
- Market Service Readiness: `GET http://127.0.0.1:8010/api/v1/health/ready`
- Life API Liveness: `GET http://127.0.0.1:8020/api/v1/health/live`
- Life API Readiness: `GET http://127.0.0.1:8020/api/v1/health/ready`

### 4.2 Prometheus Metrics
Both services export standard Prometheus metrics at `/metrics`:
- Market Service: `http://127.0.0.1:8010/metrics`
- Life API: `http://127.0.0.1:8020/metrics`

Key metrics to monitor:
- `circuit_breaker_state{source="arbeitnow"}`: `0` (Closed), `1` (Half-Open), `2` (Open)
- `batch_validation_rejected_total`: Number of batches rejected due to exceeding 30% invalidity threshold.
- `jobs_ingested_total`: Count of newly inserted jobs.
- `matching_engine_duration_seconds`: Latency of the deterministic scoring calculation.

---

## 5. Troubleshooting & Diagnostics

### Problem 1: `ConnectionRefusedError: [WinError 10061]` on port 8010 or 8020
- **Cause**: The background daemon task stopped or crashed.
- **Resolution**: Check daemon logs using `manage_task(Action='status', TaskId=...)` or relaunch uvicorn with:
  ```powershell
  uvicorn app.main:app --app-dir life/api --host 127.0.0.1 --port 8020
  ```

### Problem 2: Placeflow link returns 401 Unauthorized
- **Cause**: The student session cookie expired in Placeflow.
- **Resolution**: Re-authenticate via `POST http://127.0.0.1:8000/api/auth/login/` with `username="student"` and `password="password123"` to acquire a fresh `pf_session` token.

### Problem 3: Circuit breaker tripped to `OPEN` for a source
- **Cause**: Upstream feed had consecutive HTTP 500 or network timeouts exceeding `fail_max` (5).
- **Resolution**: The breaker will automatically transition to `HALF_OPEN` after `reset_timeout` (60s). Check `http://127.0.0.1:8010/api/v1/sources` to inspect the source's current error log.
