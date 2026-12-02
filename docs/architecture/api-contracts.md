# Meridian Life Layer: API Contracts & Interface Specifications

This document defines the versioned HTTP interfaces and JSON payloads for both the **Market Service** and the **Meridian Life API**.

---

## 1. Market Service Interface (`http://127.0.0.1:8010/api/v1`)

### 1.1 `GET /api/v1/jobs/`
Retrieves paginated, normalized active job postings.

**Query Parameters:**
- `skip` (int, default `0`): Pagination offset.
- `limit` (int, default `20`, max `100`): Page size.
- `remote_only` (bool, default `false`): Filter for remote positions.
- `source_id` (UUID, optional): Filter by source adapter.

**Response Schema (`200 OK`):**
```json
[
  {
    "id": "63db3b96-4522-4b0a-a758-f32abe0ce98b",
    "source_id": "0626616e-7cd1-4ac7-af49-61cb0ea81878",
    "source_name": "arbeitnow",
    "source_job_id": "py-lead-401",
    "title": "Senior Python Backend Engineer",
    "company": "ScaleWorks",
    "location": "Berlin, Germany",
    "description": "Building high-performance distributed systems with FastAPI and Postgres.",
    "employment_type": "Full-time",
    "salary_min": 85000.0,
    "salary_max": 110000.0,
    "salary_currency": "EUR",
    "remote": true,
    "url": "https://arbeitnow.com/jobs/py-lead-401",
    "tags": ["Python", "FastAPI", "PostgreSQL", "Docker", "Microservices"],
    "is_active": true,
    "posted_at": "2026-11-15T08:00:00Z"
  }
]
```

### 1.2 `GET /api/v1/jobs/{id}`
Retrieves a single posting by its canonical UUID.

**Response Schema (`200 OK`):**
Matches single item from `GET /api/v1/jobs/`. Returns `404 Not Found` if nonexistent.

---

## 2. Life Layer API Interface (`http://127.0.0.1:8020/api/v1`)

### 2.1 Authentication & Placeflow Linkage

#### `POST /api/v1/auth/register`
Creates a new sovereign Life User identity.
```json
// Request
{
  "email": "student@meridian.life",
  "password": "Password123!"
}

// Response (201 Created)
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "life_user_id": "842ac0e9-1ae8-4e6b-a5fc-1c5c175b7bb8"
}
```

#### `POST /api/v1/auth/link/placeflow`
Binds the student's institutional Placeflow session and captures a frozen academic snapshot.
```json
// Request (Headers: Authorization: Bearer <life_jwt>)
{
  "placeflow_token": "sess_d4LHcIGDXj..."
}

// Response (200 OK)
{
  "status": "linked",
  "provider": "placeflow",
  "student_id": "STU001",
  "name": "Aarav Sharma",
  "department": "CSE",
  "skills_count": 3
}
```

---

### 2.2 Profile, Preferences & Academic Snapshot

#### `GET /api/v1/me/profile`
Returns the merged profile containing sovereign data and latest academic snapshot.
```json
// Response (200 OK)
{
  "id": "842ac0e9-1ae8-4e6b-a5fc-1c5c175b7bb8",
  "email": "student@meridian.life",
  "status": "active",
  "created_at": "2026-11-16T10:00:00Z",
  "identity_links": [
    {
      "provider": "placeflow",
      "external_id": "STU001",
      "linked_at": "2026-11-16T10:05:00Z"
    }
  ],
  "latest_snapshot": {
    "placeflow_student_id": "STU001",
    "name": "Aarav Sharma",
    "department": "CSE",
    "cgpa": 8.9,
    "graduation_year": 2026,
    "skills": ["Java", "Spring Boot", "MySQL"],
    "snapshot_at": "2026-11-16T10:05:00Z"
  }
}
```

#### `PUT /api/v1/me/preferences`
Updates career target criteria used by the matching engine.
```json
// Request
{
  "target_roles": ["Backend Developer", "Python Developer"],
  "target_locations": ["Remote", "Berlin"],
  "min_salary": 65000.0,
  "remote_only": false
}
```

---

### 2.3 Deterministic Matching Engine

#### `GET /api/v1/market/match?limit=20`
Computes explainable, deterministic match scores between candidate attributes and live market jobs.
```json
// Response (200 OK)
[
  {
    "overall_score": 70.8,
    "explanation": "Matched 2/3 skills: Java, Spring Boot. Skills to acquire: MySQL. Matches preferred location (Dortmund). Meets minimum salary preference.",
    "breakdown": {
      "skill_score": 66.7,
      "role_score": 60.0,
      "location_score": 100.0,
      "salary_score": 75.0,
      "matched_skills": ["Java", "Spring Boot"],
      "missing_skills": ["MySQL"]
    },
    "job": {
      "id": "39171622-6503-42b7-97c6-a9054e07a9d8",
      "title": "Java Entwickler / Product Engineer",
      "company": "Ilias Vassiliou & Team",
      "location": "Dortmund, Germany",
      "remote": false,
      "salary_min": 70000.0,
      "tags": ["Java", "Spring Boot", "MySQL", "Docker"]
    }
  }
]
```

---

### 2.4 Personal Pipeline & Saved Jobs

#### `POST /api/v1/me/saved-jobs`
Saves an open-market posting and freezes an immutable snapshot of its details.
```json
// Request
{
  "market_job_id": "39171622-6503-42b7-97c6-a9054e07a9d8",
  "notes": "Target for Q1 application cycle."
}

// Response (201 Created)
{
  "id": "0b9cacc5-c90b-4edd-bc8e-425a6c7bdcb7",
  "market_job_id": "39171622-6503-42b7-97c6-a9054e07a9d8",
  "status": "saved",
  "saved_at": "2026-11-16T10:10:00Z",
  "notes": "Target for Q1 application cycle."
}
```

#### `PATCH /api/v1/me/saved-jobs/{id}`
Advances application pipeline stage (`saved` -> `applied` -> `interviewing` -> `offered` -> `rejected` -> `archived`).
```json
// Request
{
  "status": "interviewing",
  "notes": "Completed initial screening interview."
}
```

#### `GET /api/v1/me/pipeline`
Returns Kanban board groupings and full event history timeline.

---

### 2.5 Skills Gap Analysis

#### `GET /api/v1/me/skills-gap`
Analyzes market postings aligned with target roles to pinpoint missing in-demand skills.
```json
// Response (200 OK)
{
  "user_skills_count": 3,
  "target_roles": ["Backend Developer", "Software Engineer"],
  "jobs_analyzed": 14,
  "skill_gaps": [
    { "skill": "Docker", "frequency": 11, "demand_pct": 78.6 },
    { "skill": "Kubernetes", "frequency": 8, "demand_pct": 57.1 },
    { "skill": "AWS", "frequency": 6, "demand_pct": 42.9 }
  ]
}
```

---

### 2.6 Privacy, Consent & DPDP Act 2023 Compliance

#### `POST /api/v1/me/consent`
Records explicit grant or withdrawal in an immutable ledger.
```json
// Request
{
  "purpose": "ai_career_coaching",
  "status": "granted"
}
```

#### `GET /api/v1/me/export`
Exports a comprehensive, machine-readable JSON bundle containing all held user data.

#### `DELETE /api/v1/me/account`
Exercises Right to Erasure, hard-deleting the user account and all cascaded child records.
