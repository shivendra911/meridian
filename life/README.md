# Meridian Life Layer

The **Life Layer** is the personal, lifelong career and open-market dimension of Meridian.

While `placeflow/` governs the university-managed campus placement process (drives, eligibility criteria, institutional Superdays, NIRF compliance), the **Life Layer** operates as the individual's autonomous career arc in the open job market—persisting seamlessly after graduation.

---

## 🏛️ Architecture & Governance Invariants

```
Browser
  │
  ▼
Life Web (React 19 + TypeScript + Vite)     life/web/
  │
  ▼
Life API (FastAPI + SQLAlchemy 2.0)        life/api/      (Dedicated Life PostgreSQL DB)
  │    \
  │     \── Read-Only Adapter ─────────►  Placeflow     (UNTOUCHED: Django REST, MongoDB)
  │
  ▼  (Versioned HTTP + Service Key)
Market Service (Job_Data_Orchestration)     External Repo  (Dedicated Jobs PostgreSQL DB)
```

### Core Invariants

1. **Rule R1: Zero Modifications to `placeflow/`**
   - Nothing under `placeflow/` (code, tests, migrations, settings, database, documents) is modified or written to.
   - Placeflow data is accessed strictly read-only through the Anti-Corruption Layer adapter.
2. **Rule R2: CI Boundary Guard**
   - All Life Layer commits and PRs enforce that `git diff --name-only` against `main` contains zero paths starting with `placeflow/`.
3. **Dedicated Persistence Boundaries**
   - No cross-database joins.
   - Life API owns its independent PostgreSQL database (`life_user`, `external_identity`, `consent`, `student_snapshot`, `preferences`, `saved_job`, `pipeline_event`).
4. **Deterministic, Explainable Matching**
   - Matching scores are computed purely mathematically (gates G1–G6, components C1–C6).
   - Zero LLM influence in scoring or eligibility calculations.
   - 100% exclusion of protected/sensitive attributes from scoring models.
5. **DPDP Act 2023 Compliance & Consent First**
   - Explicit student opt-in required prior to importing placeflow academic or placement snapshots.
   - Consent revocation immediately purges the student snapshot.
