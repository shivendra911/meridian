"""
Mock ASGI Application simulating the authoritative Placeflow REST surface for Life tests.
Requires zero external network access, zero MongoDB, and zero running Django instances.
"""
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.requests import Request


SAMPLE_STUDENT_DOSSIER = {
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
    "ml_opt_out": False,
    "mentorship_relations": [
        {
            "from_id": "stu_21cs042",
            "to_id": "fac_rajesh_kumar",
            "relation_type": "MENTORED_BY",
            "created_at": "2024-08-01T09:00:00Z"
        }
    ]
}

SAMPLE_ACADEMIC_RECORD = {
    "student_id": "stu_21cs042",
    "name": "Priya Sharma",
    "cgpa": 8.85,
    "attendance": 92.4,
    "backlogs": 0,
    "department": "Computer Science & Engineering",
    "year": 4,
    "batch": 2025,
    "academic_records": [
        {"semester": 6, "sgpa": 9.1, "credits_earned": 24, "total_credits": 24}
    ],
    "courses": [
        {
            "course_code": "CS401",
            "course_name": "Distributed Systems",
            "credits": 4,
            "status": "COMPLETED",
            "grade": "A+"
        },
        {
            "course_code": "CS402",
            "course_name": "Cloud Computing",
            "credits": 4,
            "status": "IN_PROGRESS",
            "grade": None
        }
    ]
}

SAMPLE_SKILL_INSIGHTS = {
    "student_id": "stu_21cs042",
    "readiness_score": 87.5,
    "current_skills": ["Python", "React", "PostgreSQL"],
    "recommended_skills": ["FastAPI", "Kubernetes", "Redis"],
    "skill_gaps": [
        {"skill": "FastAPI", "demand_weight": 0.95, "category": "Backend"},
        {"skill": "Kubernetes", "demand_weight": 0.85, "category": "DevOps"}
    ]
}


def _check_auth(request: Request):
    auth = request.headers.get("authorization", "")
    if not auth.startswith("Bearer "):
        return None, JSONResponse({"error": "AuthenticationRequired"}, status_code=401)
    token = auth[7:].strip()
    if token == "server_error_token":
        return None, JSONResponse({"error": "InternalServerError"}, status_code=500)
    if token == "not_found_token":
        return None, JSONResponse({"error": "CandidateProfileNotFound"}, status_code=404)
    if token != "valid_student_token":
        return None, JSONResponse({"error": "InvalidSessionToken"}, status_code=401)
    return token, None


async def mock_student_me(request: Request):
    token, err_res = _check_auth(request)
    if err_res:
        return err_res
    return JSONResponse(SAMPLE_STUDENT_DOSSIER)


async def mock_student_academics(request: Request):
    token, err_res = _check_auth(request)
    if err_res:
        return err_res
    return JSONResponse(SAMPLE_ACADEMIC_RECORD)


async def mock_student_skills(request: Request):
    token, err_res = _check_auth(request)
    if err_res:
        return err_res
    return JSONResponse(SAMPLE_SKILL_INSIGHTS)


def create_mock_placeflow_app() -> Starlette:
    routes = [
        Route("/api/student/me/", mock_student_me, methods=["GET"]),
        Route("/api/student/academics/", mock_student_academics, methods=["GET"]),
        Route("/api/student/insights/skills/", mock_student_skills, methods=["GET"]),
    ]
    return Starlette(routes=routes)
