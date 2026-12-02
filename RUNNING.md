# Meridian Central Job Intelligence Platform — Running Guide

## Quick Start & Stop

```powershell
# Start all services (from c:\Users\shive\projects\mongoca2)
.\start_all.ps1

# Gracefully stop all services
.\stop_all.ps1

# Also stop Ollama, or skip Placeflow:
.\stop_all.ps1 -IncludeOllama
.\stop_all.ps1 -SkipPlaceflow
```

`start_all.ps1` opens **5 separate PowerShell windows**, one per service. Wait ~5–10 seconds for each to initialize. `stop_all.ps1` sends graceful close signals to each service's process tree, waits for the ports to release, and cleans up any remaining reloader/child processes.

---

## Service Map

| Service | Port | Description |
|---|---|---|
| Market Service (Scrapper) | **8010** | Central job repository + ATS scraper hub |
| Life Layer API | **8020** | Student matching, ML scoring, Admin API |
| Life Web | **5174** | Student UI + Admin Dashboard |
| Placeflow Django | **8000** | ⚠️ NEVER MODIFY — legacy protected service |
| Placeflow Frontend | **5173** | ⚠️ NEVER MODIFY — legacy protected service |
| Gemini API (optional) | Cloud | LLM for JD structuring (`GEMINI_API_KEY` in `Scrapper/.env`; deterministic fallback if unset) |

> [!IMPORTANT]
> **NEVER** modify anything under `placeflow/` or `meridian/placeflow/`. This is enforced by `life/scripts/check-placeflow-clean.py`.

---

## Individual Service Commands

### 1. Market Service (Central Scrapper) — Port 8010

```powershell
# From any directory
c:\Users\shive\projects\Scrapper\.venv\Scripts\uvicorn.exe `
    app.main:app `
    --app-dir c:\Users\shive\projects\Scrapper `
    --host 127.0.0.1 --port 8010 --reload
```

**Swagger docs:** http://localhost:8010/docs  
**Key endpoints:**
- `GET  /api/v1/jobs/` — paginated job catalog
- `GET  /api/v1/jobs/stats` — geographic/employer breakdown
- `GET  /api/v1/jobs/admin/stats` — admin-level stats
- `GET  /api/v1/sources/` — all registered ATS sources
- `GET  /api/v1/sources/stats` — scrape success/failure rates
- `GET  /api/v1/sources/logs` — recent ingestion log entries
- `POST /api/v1/sources/` — register new ATS source
- `POST /api/v1/sources/{name}/trigger` — on-demand scrape
- `PATCH /api/v1/sources/{name}/toggle` — pause/resume source
- `DELETE /api/v1/sources/{name}` — remove source

**DB:** `c:\Users\shive\projects\Scrapper\jobingestion.db` (SQLite, 555+ jobs)

---

### 2. Life Layer API — Port 8020

```powershell
# From c:\Users\shive\projects\mongoca2
$env:PYTHONPATH = "life/api"
c:\Users\shive\projects\Scrapper\.venv\Scripts\uvicorn.exe `
    app.main:app `
    --app-dir c:\Users\shive\projects\mongoca2\life\api `
    --host 127.0.0.1 --port 8020 --reload
```

**Swagger docs:** http://localhost:8020/api/docs  
**Key endpoints:**
- `POST /api/v1/auth/login` — demo student login
- `GET  /api/v1/jobs/market/match` — ML-scored job matches for logged-in student
- `GET  /api/v1/admin/hub/stats` — cross-service aggregate metrics
- `GET  /api/v1/admin/hub/jobs` — search/filter central catalog
- `GET  /api/v1/admin/sources` — scraper source control
- `POST /api/v1/admin/sources/{name}/trigger` — trigger ATS scrape
- `GET  /api/v1/admin/students` — all students with snapshots
- `GET  /api/v1/admin/students/{id}/matches` — preview scored matches
- `POST /api/v1/admin/students/{id}/push` — push job to student pipeline
- `POST /api/v1/admin/push/broadcast` — batch redistribute to all students
- `GET  /api/v1/admin/distribution/history` — distribution audit log

**Demo login:**
```json
{ "email": "demo.student@meridian.life", "password": "demo1234" }
```

**DB:** `c:\Users\shive\projects\mongoca2\life\api\life.db` (SQLite)

---

### 3. Life Web (Student + Admin UI) — Port 5174

```powershell
# From c:\Users\shive\projects\mongoca2
npm --prefix life/web run dev
```

**URL:** http://localhost:5174  
**Admin tab:** Click the "Admin" tab in the top nav to access:
- Hub Analytics dashboard
- Central Job Catalog (search, inspect JD, push to student)
- Scraper Control Center (trigger, pause, delete, register sources)
- Student Redistribution (match preview, direct push, broadcast)

---

### 4. Placeflow Django — Port 8000

> ⚠️ **DO NOT MODIFY THIS SERVICE**

```powershell
# From c:\Users\shive\projects\mongoca2
c:\Users\shive\projects\mongoca2\placeflow\.venv\Scripts\python.exe `
    placeflow/manage.py runserver 127.0.0.1:8000
```

---

### 5. Placeflow Frontend — Port 5173

> ⚠️ **DO NOT MODIFY THIS SERVICE**

```powershell
# From c:\Users\shive\projects\mongoca2
npm --prefix placeflow/frontend run dev
```

---

### 6. Gemini API (LLM Intelligence — Replaces Local LLaMA)

Add your key to `c:\Users\shive\projects\Scrapper\.env` and `c:\Users\shive\projects\mongoca2\life\api\.env` (or set `$env:GEMINI_API_KEY` in your shell):

```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

If `GEMINI_API_KEY` is not set or the API is unavailable, `GeminiService` automatically falls back to `OfflineDeterministicParser` — zero crashes, deterministic extraction only.  
*(Optional legacy local LLM: pass `-WithOllama` to `.\start_all.ps1` if you ever want to launch Ollama on port `11434`.)*

---

## Run All Tests

```powershell
# From c:\Users\shive\projects\mongoca2
.\run_tests.ps1
```

Or individually:

---

## Test Suite Reference

### A. Scrapper Tests — 56 tests

```powershell
c:\Users\shive\projects\Scrapper\.venv\Scripts\pytest.exe `
    c:\Users\shive\projects\Scrapper\tests -v --tb=short
```

| Test File | What It Tests | Count |
|---|---|---|
| `test_adapters.py` | Lever / Greenhouse / SmartRecruiters adapter URL-building and field mapping | ~8 |
| `test_characterization.py` | API endpoint contract shapes (sources, jobs, stats) — regression guard | ~6 |
| `test_crawler_step1.py` | Crawler Step 1: raw HTML fetch and URL extraction | ~4 |
| `test_crawler_step2.py` | Crawler Step 2: JD content normalization | ~4 |
| `test_crawler_step3.py` | Crawler Step 3: skill tag extraction | ~4 |
| `test_crawler_step6_7.py` | Crawler Steps 6–7: deduplication + storage commit | ~4 |
| `test_deduplicator_stress.py` | Hash-based deduplication under high job-volume stress | ~6 |
| `test_enricher.py` | Salary extraction (INR, USD, LPA, CTC), currency normalization | ~8 |
| `test_hiring_system_adapter.py` | ATS adapter unit tests for all 3 protocols | ~6 |
| `test_ingestion_orchestrator.py` | Orchestrator integration: source → crawl → enrich → store | ~4 |
| `test_resilience_chaos.py` | Circuit breaker trips, retry with exponential backoff, 503 fallback | ~6 |
| `test_sandbox_scenarios.py` | Sandbox URL safety checks, rate-limit enforcement | ~4 |

---

### B. Life API Tests — 17 tests

```powershell
# From c:\Users\shive\projects\mongoca2
$env:PYTHONPATH = "life/api"
c:\Users\shive\projects\Scrapper\.venv\Scripts\pytest.exe life/api/tests -v --tb=short
```

| Test File | What It Tests |
|---|---|
| `test_life_api_e2e.py` | Full end-to-end: auth → snapshot → match → save → pipeline |
| `test_market_client.py` | MarketClient adapter: list_jobs, get_job, search, hub stats methods |
| `test_matching_engine.py` | DeterministicMatchingEngine: skill overlap scoring, CGPA weighting, rank order |
| `test_placeflow_adapter.py` | Placeflow read adapter: student lookup, snapshot fetch (read-only) |

---

### C. Placeflow Guard — R2 Constraint

```powershell
# From c:\Users\shive\projects\mongoca2
python life/scripts/check-placeflow-clean.py origin/main
```

**Must always output:** `✓ Placeflow boundary: CLEAN (0 files modified)`  
This runs against `git diff origin/main` and fails if any file under `placeflow/` or `meridian/placeflow/` has been modified.

---

### D. Life Web TypeScript Build

```powershell
# From c:\Users\shive\projects\mongoca2
npm --prefix life/web run build
```

**Must output:** `✓ built in X.XXs` with 0 TypeScript errors.

---

## Data Re-Ingestion

If the job database needs to be repopulated from scratch:

```powershell
# Full re-ingestion: 15 ATS feeds, ~555 live jobs
# Takes ~2-3 minutes (rate-limited, polite scraping)
c:\Users\shive\projects\Scrapper\.venv\Scripts\python.exe `
    c:\Users\shive\projects\Scrapper\run_clean_central_ingest.py
```

**Sources ingested (15 companies, 3 ATS protocols):**

| Company | ATS Protocol | HQ |
|---|---|---|
| Paytm | Lever | Noida |
| Swiggy | SmartRecruiters | Bengaluru |
| Meesho | Lever | Bengaluru |
| Groww | Greenhouse | Bengaluru |
| InMobi | Greenhouse | Bengaluru |
| Thoughtworks | Greenhouse | Bengaluru |
| Zeta | Lever | Mumbai |
| CRED | Lever | Bengaluru |
| Pocket FM | Lever | Bengaluru |
| Instawork | Greenhouse | Bengaluru |
| Slice | Greenhouse | Bengaluru |
| Unacademy | SmartRecruiters | Bengaluru |
| Cars24 | SmartRecruiters | Gurugram |
| InterviewBit | SmartRecruiters | Bengaluru |
| Upstox | SmartRecruiters | Mumbai |

---

## Architecture Overview

```
User Browser (port 5174)
    └─ Life Web (React/Vite)
           │  REST
           ▼
    Life Layer API (port 8020)  ←──→  Ollama ML (port 11434, optional)
           │                           llama3.2:3b
           │  REST (MarketClient)
           ▼
    Market Service / Scrapper (port 8010)
           │
           │  SQLite
           ▼
    jobingestion.db  ←──  ATS Scheduler (hourly)
                              Lever / Greenhouse / SmartRecruiters
```

**Placeflow is a completely separate system (ports 8000/5173) — never integrated, never modified.**

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| "Delhi NCR" shows no jobs | Services not running. Run `.\start_all.ps1` and wait 10s |
| Life API returns 401 | Log in first at `/api/v1/auth/login` |
| Market Service returns 500 | Check if `jobingestion.db` exists in Scrapper dir |
| Admin panel shows "Network error" | Ensure both port 8010 and 8020 are running |
| Ollama scoring not activating | Run `ollama serve` + `ollama pull llama3.2:3b` |
| TypeScript build fails | Run `npm --prefix life/web install` first |
