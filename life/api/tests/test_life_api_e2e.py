"""
End-to-end integration tests for Meridian Life Layer API.

Flow verified:
1. Register Life User -> JWT token issued.
2. Link Placeflow identity -> validates token, captures frozen StudentSnapshot.
3. Fetch User Profile -> confirms merged identity and snapshot.
4. Set User Preferences -> updates target roles, locations, salary.
5. Query Open-Market Match -> returns deterministically scored & ranked job matches.
6. Save Job -> freezes job snapshot in life DB.
7. Advance Pipeline Status -> records transition event in pipeline history.
8. Query Pipeline Overview -> validates stage buckets and timeline.
9. Query Skills Gap Analysis -> computes missing in-demand skills for target roles.
10. Record Consent (DPDP) -> logs grant in immutable ledger.
11. Data Portability Export -> outputs complete JSON bundle of personal data.
12. Right to Erasure Delete -> irreversibly removes user and all dependent records.
"""
import uuid
import httpx
import pytest
from fastapi.testclient import TestClient
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.requests import Request

from app.main import app
from app.api.deps import get_placeflow_client, get_market_client
from app.adapters.placeflow import PlaceflowClient
from app.adapters.market_client import MarketClient
from tests.fixtures.placeflow_mock import create_mock_placeflow_app

TEST_MARKET_JOB_ID = "63db3b96-4522-4b0a-a758-f32abe0ce98b"

MOCK_MARKET_JOB = {
    "id": TEST_MARKET_JOB_ID,
    "source_id": "0626616e-7cd1-4ac7-af49-61cb0ea81878",
    "source_name": "arbeitnow",
    "source_job_id": "py-stripe-001",
    "title": "Backend Software Engineer",
    "company": "Stripe",
    "location": "Remote, Global",
    "description": "Looking for Python and FastAPI developers to build payments.",
    "employment_type": "Full-time",
    "salary_min": 110000.0,
    "salary_max": 150000.0,
    "salary_currency": "USD",
    "remote": True,
    "url": "https://stripe.com/jobs/py-stripe-001",
    "tags": ["Python", "FastAPI", "PostgreSQL", "Docker"],
    "is_active": True,
}


@pytest.fixture(scope="module")
def mock_market_app():
    async def list_jobs(request: Request):
        return JSONResponse([MOCK_MARKET_JOB])

    async def get_job(request: Request):
        return JSONResponse(MOCK_MARKET_JOB)

    routes = [
        Route("/api/v1/jobs", list_jobs, methods=["GET"]),
        Route("/api/v1/jobs/{job_id}", get_job, methods=["GET"]),
    ]
    return Starlette(routes=routes)


@pytest.fixture
def client(mock_market_app):
    # Setup in-memory mock transports
    mock_pf_app = create_mock_placeflow_app()
    pf_client = PlaceflowClient(
        base_url="http://mock-placeflow",
        transport=httpx.ASGITransport(app=mock_pf_app),
    )
    mkt_client = MarketClient(
        base_url="http://mock-market",
        transport=httpx.ASGITransport(app=mock_market_app),
    )

    app.dependency_overrides[get_placeflow_client] = lambda: pf_client
    app.dependency_overrides[get_market_client] = lambda: mkt_client

    with TestClient(app, raise_server_exceptions=False) as c:
        yield c

    app.dependency_overrides.clear()


def test_full_life_cycle_e2e(client):
    test_email = f"student_{uuid.uuid4().hex[:6]}@meridian.edu"
    test_password = "SecurePassword123!"

    # 1. Register Life User
    reg_res = client.post("/api/v1/auth/register", json={
        "email": test_email,
        "password": test_password,
    })
    assert reg_res.status_code == 201
    auth_data = reg_res.json()
    token = auth_data["access_token"]
    assert token is not None
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Link Placeflow Identity
    link_res = client.post(
        "/api/v1/auth/link/placeflow",
        json={"placeflow_token": "valid_student_token"},
        headers=headers,
    )
    assert link_res.status_code == 200
    link_data = link_res.json()
    assert link_data["status"] == "linked"
    assert link_data["student_id"] == "stu_21cs042"

    # 3. View Profile
    prof_res = client.get("/api/v1/me/profile", headers=headers)
    assert prof_res.status_code == 200
    prof = prof_res.json()
    assert prof["email"] == test_email
    assert len(prof["identity_links"]) == 1
    assert prof["latest_snapshot"]["placeflow_student_id"] == "stu_21cs042"
    assert "Python" in prof["latest_snapshot"]["skills"]

    # 4. Update Preferences
    pref_res = client.put(
        "/api/v1/me/preferences",
        json={
            "target_roles": ["Backend Software Engineer", "Python Developer"],
            "target_locations": ["Remote"],
            "min_salary": 90000.0,
            "remote_only": True,
        },
        headers=headers,
    )
    assert pref_res.status_code == 200
    assert pref_res.json()["status"] == "updated"

    # 5. Query Open-Market Job Matches
    match_res = client.get("/api/v1/market/match", headers=headers)
    assert match_res.status_code == 200
    matches = match_res.json()
    assert isinstance(matches, list)
    assert len(matches) >= 1
    top_match = matches[0]
    assert top_match["overall_score"] >= 80.0
    assert "Python" in top_match["breakdown"]["matched_skills"]
    assert "Remote" in top_match["explanation"]

    # 6. Save a Job
    save_res = client.post(
        "/api/v1/me/saved-jobs",
        json={"market_job_id": TEST_MARKET_JOB_ID, "notes": "Applied on portal"},
        headers=headers,
    )
    assert save_res.status_code == 201
    save_data = save_res.json()
    assert save_data["status"] == "saved"
    saved_id = save_data["saved_job_id"]

    # 7. Update Job Status to 'applied'
    patch_res = client.patch(
        f"/api/v1/me/saved-jobs/{saved_id}",
        json={"status": "applied", "notes": "Submitted custom resume"},
        headers=headers,
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["to_status"] == "applied"

    # 8. Get Personal Pipeline
    pipe_res = client.get("/api/v1/me/pipeline", headers=headers)
    assert pipe_res.status_code == 200
    pipeline = pipe_res.json()
    assert pipeline["summary"]["applied"] == 1
    assert len(pipeline["stages"]["applied"]) == 1
    assert len(pipeline["timeline"]) >= 2  # saved -> applied

    # 9. Query Skills Gap Analysis
    gap_res = client.get("/api/v1/me/skills-gap", headers=headers)
    assert gap_res.status_code == 200
    gap_data = gap_res.json()
    assert gap_data["jobs_analyzed"] >= 1
    assert isinstance(gap_data["skill_gaps"], list)

    # 10. Record Consent (DPDP)
    consent_res = client.post(
        "/api/v1/me/consent",
        json={"purpose": "market_job_matching", "status": "granted"},
        headers=headers,
    )
    assert consent_res.status_code == 200
    assert consent_res.json()["action"] == "granted"

    # 11. Data Portability Export
    export_res = client.post("/api/v1/me/export", headers=headers)
    assert export_res.status_code == 200
    export_data = export_res.json()
    assert export_data["export_metadata"]["dpdp_compliant"] is True
    assert export_data["user_profile"]["email"] == test_email
    assert len(export_data["career_pipeline"]) == 1

    # 12. Right to Erasure (Delete Account)
    del_res = client.delete("/api/v1/me", headers=headers)
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "deleted"

    # Verify Account No Longer Exists
    check_res = client.get("/api/v1/me/profile", headers=headers)
    assert check_res.status_code == 401
