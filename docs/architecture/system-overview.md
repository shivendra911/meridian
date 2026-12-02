# Meridian Life Layer: System Overview & Architecture

## 1. Executive Summary

Meridian Life Layer is a sovereign open-market career platform designed to extend the student's career arc beyond university graduation. While **Placeflow** serves as the institutional campus placement management ERP, the **Life Layer** empowers individuals to track open-market opportunities, measure skills gaps, and manage a personal application pipeline without institutional dependence or vendor lock-in.

The design strictly obeys an **Anti-Corruption Layer (ACL)** pattern:
- **Placeflow is 100% UNTOUCHED and READ-ONLY** (zero database writes, zero altered endpoints, zero modified files in `placeflow/**`).
- **Market Service** runs as a standalone job ingestion and skill taxonomy engine.
- **Life API** owns user sovereign data, immutable academic snapshots, consent ledgers, saved jobs, and pipeline state.
- **Life Web** provides a responsive React 19 UI styled with Meridian design tokens (Cardinal `#8C1515` and Navy `#0B1B3D`).

---

## 2. Distributed Architecture Diagram

```mermaid
flowchart TD
    subgraph Client ["Frontend Clients"]
        Browser["Student / Alumni Browser"]
        PF_Web["Placeflow Web (Port 5173)<br/>Campus Placement Portal"]
        Life_Web["Life Web (Port 5174)<br/>Sovereign Career Portal"]
    end

    subgraph Life_Tier ["Meridian Life Layer (life/)"]
        Life_API["Life API (Port 8020)<br/>FastAPI • SQLAlchemy 2.0"]
        Life_DB[("Life DB<br/>PostgreSQL / SQLite<br/>Users • Snapshots • Pipeline")]
        Match_Engine["Deterministic Matching Engine<br/>Zero LLM • 100% Explainable"]
        Life_ACL["Placeflow ACL Adapter<br/>REST Client (Token-Bound)"]
    end

    subgraph Market_Tier ["Market Service (Job_Data_Orchestration)"]
        Market_API["Market API (Port 8010)<br/>FastAPI • Prometheus"]
        Market_DB[("Market DB<br/>PostgreSQL / SQLite<br/>740+ Jobs • Dedup • Breakers")]
        Enricher["Skill Taxonomy Enricher<br/>200+ Canonical Tech Skills"]
        Ingest_Workers["Ingestion Workers<br/>Arbeitnow • Remotive • HN"]
    end

    subgraph Institutional_Tier ["Institutional Campus Tier (placeflow/ - UNTOUCHED)"]
        PF_API["Placeflow API (Port 8000)<br/>Django 5.x REST Framework"]
        PF_DB[("Placeflow DB<br/>MongoDB 7 rs0<br/>college_placement_db")]
    end

    Browser -->|Port 5173| PF_Web
    Browser -->|Port 5174| Life_Web

    Life_Web -->|Reverse Proxy /api/v1| Life_API
    Life_API --> Life_DB
    Life_API --> Match_Engine
    Life_API --> Life_ACL

    Life_ACL -->|HTTP GET Read-Only Bearer Token| PF_API
    PF_API --> PF_DB

    Life_API -->|HTTP GET /api/v1/jobs| Market_API
    Market_API --> Market_DB
    Ingest_Workers --> Enricher
    Enricher --> Market_DB
```

---

## 3. Layer Ownership Matrix

| Dimension | Institutional Campus (`placeflow/`) | Market Service (`Job_Data_Orchestration`) | Life Layer API (`life/api/`) | Life Web (`life/web/`) |
| :--- | :--- | :--- | :--- | :--- |
| **System of Record** | Institutional truth: drives, batches, eligibility, TPO approvals | Global open-market job postings, dedup hashes, source breakers | Personal sovereign identity, frozen snapshots, career pipeline, DPDP consent | Client-side visual state, routing, token storage |
| **Database** | MongoDB 7 (`college_placement_db`) | PostgreSQL / SQLite (`jobingestion.db`) | PostgreSQL / SQLite (`life.db`) | LocalStorage (JWT auth token only) |
| **Placeflow Access** | Native internal access | **None** (zero knowledge of students or Placeflow) | **Strictly Read-Only** via student-bound JWT / session bearer | **None** (calls only Life API) |
| **Runtime Stack** | Python 3.10+, Django 5, DRF, Motor | Python 3.12, FastAPI, SQLAlchemy 2.0 | Python 3.12, FastAPI, SQLAlchemy 2.0 | React 19, TypeScript, Vite, Tailwind v4 |
| **Port Allocation** | `8000` (API), `5173` (Frontend) | `8010` (API & Metrics) | `8020` (API & Metrics) | `5174` (Frontend Dev Server) |
| **Modifications Permitted** | **ZERO (Hard Rule R1)** | Non-destructive, additive v1 endpoints | Full ownership in `life/` | Full ownership in `life/web/` |

---

## 4. Key Architectural Decisions (ADR Summary)

1. **ADR-0001: Anti-Corruption Layer (ACL) for Placeflow Integration (D1, D2)**
   - Placeflow is treated as an external, immutable legacy boundary.
   - All access happens over HTTP via `PlaceflowClient` bound to the student's own active session token (`D2(a)`).
   - If an endpoint is missing, direct database access is restricted to an approved read-only MongoDB user (`D2(b)`).
2. **ADR-0002: Sovereign Primary Key & External Identity Linkage (D5)**
   - Primary key is an internal UUID `life_user_id`.
   - Campus identities are linked as external provider rows (`identity_links`).
   - Ensures the alumni's career portal remains fully operational even if university credentials expire.
3. **ADR-0003: Deterministic & Explainable Matching (R9, D8)**
   - Scoring algorithm is 100% deterministic (0% LLM hallucination).
   - Weighted score: Skills Match (50%), Role Title Match (25%), Location/Remote Match (15%), Salary Floor (10%).
   - Demographically neutral: candidate input schemas exclude gender, caste, age, ethnicity, or photos.
4. **ADR-0004: DPDP Act 2023 Sovereign Privacy Posture (D6)**
   - Affirmative consent ledger recording all grants/withdrawals with SHA-256 IP hashing.
   - Section 10 machine-readable data portability export (`GET /api/v1/me/export`).
   - Section 10 hard right to erasure (`DELETE /api/v1/me/account`).
5. **ADR-0005: Frozen Job Snapshotting (D7)**
   - When a user saves an open-market posting, the posting's content (title, description, company, salary, tags) is frozen into the Life DB.
   - Prevents stale links, broken cards, or mutated postings when jobs expire from market feeds.

---

## 5. Network Topology & Ports

| Service | Protocol | Host / Port | Health Probe | Primary Function |
| :--- | :--- | :--- | :--- | :--- |
| **Placeflow Backend** | HTTP / JSON | `127.0.0.1:8000` | `GET /api/overview/` | Institutional placement system |
| **Placeflow Frontend** | HTTP / HTML | `127.0.0.1:5173` | Root `/` | Campus placement UI |
| **Market Service** | HTTP / REST | `127.0.0.1:8010` | `GET /api/v1/health/ready` | Open-market job ingestion & taxonomy |
| **Life API** | HTTP / REST | `127.0.0.1:8020` | `GET /api/v1/health/ready` | Life layer business logic & matching |
| **Life Web** | HTTP / HTML | `127.0.0.1:5174` | Root `/` | Sovereign life layer frontend |
