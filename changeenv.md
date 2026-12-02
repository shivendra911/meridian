# Life and Placeflow Environment Changes

## Summary

Life was accidentally set up using the existing `placeflow/.venv` environment. A dedicated virtual environment was created for Life and its dependencies were moved there. The Placeflow environment and global Python environment were then cleaned.

## Changes Made

- Created `life/api/.venv` for the Meridian Life FastAPI application.
- Installed Life runtime and test dependencies into `life/api/.venv`.
- Updated `life/api/requirements.txt` with dependencies required by Life:
  - `aiosqlite`
  - `python-jose`
  - `tenacity`
  - `email-validator`
- Stopped the Life API process running under `placeflow/.venv`.
- Relaunched the Life API under `life/api/.venv`.
- Removed Life-specific packages from `placeflow/.venv`, including FastAPI, Uvicorn, SQLAlchemy, Pydantic, Python-Jose, Tenacity, Email Validator, AioSQLite, AsyncPG, Alembic, Structlog, Prometheus Client, and related HTTP/server dependencies.
- Confirmed that the global Python environment does not contain the Life-specific packages.

## Dedicated Environments

### Placeflow

```powershell
cd C:\Users\shive\projects\mongoca2\placeflow
.\.venv\Scripts\Activate.ps1
python manage.py runserver 127.0.0.1:8000
```

### Life API

```powershell
cd C:\Users\shive\projects\mongoca2
.\life\api\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir life/api --host 127.0.0.1 --port 8020
```

### Life Frontend

```powershell
cd C:\Users\shive\projects\mongoca2\life\web
npm run dev -- --host 127.0.0.1
```

## Verification

- Life API health: `http://127.0.0.1:8020/api/v1/health/live`
- Life API ready: `http://127.0.0.1:8020/api/v1/health/ready`
- Life frontend: `http://127.0.0.1:5174`
- Placeflow API: `http://127.0.0.1:8000`
- Placeflow frontend: `http://127.0.0.1:5173`
- Life API test suite: 17 tests passed.
- Life demo login and profile retrieval were verified through the Life frontend proxy.
- Placeflow `python manage.py check` completed without issues.
- Package isolation checks confirmed that Life-specific dependencies are available in `life/api/.venv` but not in `placeflow/.venv` or the global Python environment.

## Life Market-Matching Failure

### Root Causes

- The Market Service was not running on port `8010`, so Life API calls to `http://127.0.0.1:8010/api/v1/jobs/` returned connection failures.
- The Life API matching endpoint retried the unavailable Market Service and then returned HTTP `500 Internal Server Error`.
- The Life API process had originally been relaunched outside `life/api/.venv`; it was stopped and restarted using `life/api/.venv`.
- The Market Service has its own `Scrapper/.venv`, and its dependencies were not isolated from the rest of the system.

### Resolution

- Installed the Scrapper dependencies in `C:\Users\shive\projects\Scrapper\.venv`.
- Started the Market Service with `C:\Users\shive\projects\Scrapper\.venv\Scripts\Activate.ps1`.
- Started the Life API using `C:\Users\shive\projects\mongoca2\life\api\.venv\Scripts\python.exe`.
- Verified Market readiness at `http://127.0.0.1:8010/api/v1/health/ready`.
- Verified all Life matching requests through `http://127.0.0.1:5174/api/v1/market/match`.

### Verified Results

- `GET /api/v1/market/match?limit=100`: HTTP `200`
- `GET /api/v1/market/match?limit=100&location=Mumbai`: HTTP `200`
- `GET /api/v1/market/match?limit=100&location=Chennai`: HTTP `200`
- Market Service: healthy on port `8010`
- Life API: healthy on port `8020`

## Complete Four-Service Startup

### Market Service

```powershell
cd C:\Users\shive\projects\Scrapper
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --host 127.0.0.1 --port 8010
```

### Life API

```powershell
cd C:\Users\shive\projects\mongoca2
.\life\api\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir life/api --host 127.0.0.1 --port 8020
```
