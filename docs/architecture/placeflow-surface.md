# Placeflow Authoritative Read Surface

**Target System**: Meridian Campus ERP (`placeflow/`)  
**Access Model**: Strictly Read-Only (Anti-Corruption Layer, Rules R1 & R3)  
**Authentication**: Student Session Bearer Token (CAMP-02 IAM)  
**Date**: 2026-11-16  

---

## 1. Authentication & Session Model

Placeflow uses the CAMP-02 authentication and session framework (`api/auth/authentication.py`, `camp_02/sessions.py`):

- **Login Endpoint**: `POST /api/auth/login/`
  - **Request Body**: `{"username": "<str>", "password": "<str>", "tenant_id": "<str, optional>"}`
  - **Response (200 OK)**:
    ```json
    {
      "me": {
        "user_id": "acc_...",
        "username": "student_roll",
        "email": "student@college.edu",
        "tenant_id": "ten_default",
        "institution_id": "inst_default",
        "active_role": "student",
        "roles": ["student"],
        "subject": {
          "type": "student",
          "id": "stu_..."
        }
      }
    }
    ```
  - **Session Cookie**: Sets `pf_session` HttpOnly cookie containing a 64-char hex raw session token.
  - **Token Lifetime**: 24 hours sliding expiration.
- **API Token Header**: All REST endpoints accept the session token as:
  ```http
  Authorization: Bearer <raw_token>
  X-Tenant-ID: <tenant_id> (optional, validated against session)
  ```
- **Logout Endpoint**: `POST /api/auth/logout/` (Revokes session in database).

---

## 2. Authoritative Student Read Endpoints

All student portal endpoints enforce the `student` portal role gate and strictly extract candidate identity from the authenticated Principal context (IDOR-immune).

### 2.1 Principal Identity: `GET /api/auth/me/`
- **Permissions**: `IsAuthenticated`
- **Headers**: `Authorization: Bearer <token>`
- **Response Shape (200 OK)**:
  ```json
  {
    "user_id": "acc_01jk8...",
    "username": "21CS042",
    "email": "priya.sharma@meridian.edu",
    "display_name": "Priya Sharma",
    "active_role": "student",
    "tenant_id": "ten_meridian",
    "institution_id": "inst_engineering",
    "subject": {
      "type": "student",
      "id": "stu_21cs042"
    }
  }
  ```

### 2.2 Career Profile Dossier: `GET /api/student/me/`
- **Permissions**: `student.profile.read`
- **Headers**: `Authorization: Bearer <token>`
- **Response Shape (200 OK)**:
  ```json
  {
    "student_id": "stu_21cs042",
    "name": "Priya Sharma",
    "email": "priya.sharma@meridian.edu",
    "department": "Computer Science & Engineering",
    "batch": 2025,
    "year": 4,
    "cgpa": 8.85,
    "skills": ["Python", "React", "PostgreSQL", "Docker", "Machine Learning"],
    "placement_status": "UNPLACED",
    "phone": "+91 98765 43210",
    "remarks": "Dean's Honor List",
    "ml_opt_out": false,
    "mentorship_relations": [
      {
        "from_id": "stu_21cs042",
        "to_id": "fac_rajesh_kumar",
        "relation_type": "MENTORED_BY",
        "created_at": "2024-08-01T09:00:00Z"
      }
    ]
  }
  ```

### 2.3 Academic Standing & Ledger: `GET /api/student/academics/`
- **Permissions**: `student.profile.read` or `academic.registration.self`
- **Headers**: `Authorization: Bearer <token>`
- **Response Shape (200 OK)**:
  ```json
  {
    "student_id": "stu_21cs042",
    "name": "Priya Sharma",
    "cgpa": 8.85,
    "attendance": 92.4,
    "backlogs": 0,
    "department": "Computer Science & Engineering",
    "year": 4,
    "batch": 2025,
    "academic_records": [
      {
        "semester": 6,
        "sgpa": 9.1,
        "credits_earned": 24,
        "total_credits": 24
      }
    ],
    "courses": [
      {
        "course_code": "CS401",
        "course_name": "Distributed Systems",
        "credits": 4,
        "status": "COMPLETED",
        "grade": "A+"
      }
    ]
  }
  ```

### 2.4 Skill Gap Analysis & Recommendations: `GET /api/student/insights/skills/`
- **Permissions**: `student.profile.read`
- **Headers**: `Authorization: Bearer <token>`
- **Response Shape (200 OK)**:
  ```json
  {
    "student_id": "stu_21cs042",
    "readiness_score": 87.5,
    "current_skills": ["Python", "React", "PostgreSQL"],
    "recommended_skills": ["FastAPI", "Kubernetes", "Redis", "Kafka"],
    "skill_gaps": [
      {
        "skill": "FastAPI",
        "demand_weight": 0.92,
        "category": "Backend Engineering"
      }
    ]
  }
  ```

### 2.5 Placement Probability & Readiness Band: `GET /api/student/insights/readiness/`
- **Permissions**: `student.profile.read`
- **Headers**: `Authorization: Bearer <token>`
- **Response Shape (200 OK)**:
  ```json
  {
    "student_id": "stu_21cs042",
    "readiness_band": "TIER_1_SUPERDAY",
    "placement_probability": 0.942,
    "percentile": 96.5,
    "drivers": [
      {"factor": "CGPA", "impact": "POSITIVE", "weight": 0.45},
      {"factor": "Verified Projects", "impact": "POSITIVE", "weight": 0.35}
    ]
  }
  ```

---

## 3. Gap Analysis & Architecture Evaluation (Decision D2)

- **D2(a) Capability**: The existing REST API surface covers 100% of candidate profile, skills, academic records, and career standing required by the Meridian Life Layer.
- **No Direct DB Access Required**: Because all data can be retrieved using the authenticated student's Bearer token through `GET /api/student/me/` and `GET /api/student/academics/`, direct MongoDB connections (D2(b)) are **not needed** for runtime operation.
- **Fallback Policy**: D2(b) remains reserved exclusively as a disaster recovery fallback for historical bulk migrations if university SSO is deprecated.
