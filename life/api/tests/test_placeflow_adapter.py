"""
Tests for Placeflow Read-Only Anti-Corruption Adapter.

Verifies:
- Translation of raw Placeflow responses into Life domain types.
- Error mappings (401/403 -> PlaceflowAuthError, 404 -> PlaceflowUserNotFound, 5xx/network -> PlaceflowUnavailable).
- Invariant Rule R3: Zero write methods exist on PlaceflowClient.
- Zero reliance on live MongoDB or running Django servers.
"""
import inspect
import httpx
import pytest

from app.adapters.placeflow import PlaceflowClient
from app.core.exceptions import (
    PlaceflowAuthError,
    PlaceflowUserNotFound,
    PlaceflowUnavailable,
)
from app.domain.placeflow import (
    PlaceflowStudentProfile,
    PlaceflowSkill,
    PlaceflowAcademicSummary,
)
from tests.fixtures.placeflow_mock import create_mock_placeflow_app


@pytest.fixture
def mock_client():
    app = create_mock_placeflow_app()
    transport = httpx.ASGITransport(app=app)
    return PlaceflowClient(base_url="http://mock-placeflow.internal", transport=transport)


@pytest.mark.asyncio
async def test_get_student_profile_success(mock_client):
    profile = await mock_client.get_student_profile("valid_student_token")
    assert isinstance(profile, PlaceflowStudentProfile)
    assert profile.student_id == "stu_21cs042"
    assert profile.name == "Priya Sharma"
    assert profile.email == "priya.sharma@meridian.edu"
    assert profile.cgpa == 8.85
    assert "Python" in profile.skills
    assert "Machine Learning" in profile.skills
    assert len(profile.mentorship_relations) == 1
    assert profile.mentorship_relations[0]["to_id"] == "fac_rajesh_kumar"


@pytest.mark.asyncio
async def test_get_student_skills_merges_dossier_and_insights(mock_client):
    skills = await mock_client.get_student_skills("valid_student_token")
    assert isinstance(skills, list)
    assert len(skills) >= 5

    skill_names = [s.name for s in skills]
    # From Dossier (verified)
    assert "Python" in skill_names
    assert "PostgreSQL" in skill_names

    # From Insights (recommendation / unverified)
    assert "FastAPI" in skill_names
    assert "Kubernetes" in skill_names

    fastapi_skill = next(s for s in skills if s.name == "FastAPI")
    assert fastapi_skill.is_verified is False
    assert fastapi_skill.demand_weight == 0.95

    python_skill = next(s for s in skills if s.name == "Python")
    assert python_skill.is_verified is True
    assert python_skill.demand_weight == 1.0


@pytest.mark.asyncio
async def test_get_academic_summary_success(mock_client):
    summary = await mock_client.get_academic_summary("valid_student_token")
    assert isinstance(summary, PlaceflowAcademicSummary)
    assert summary.student_id == "stu_21cs042"
    assert summary.cgpa == 8.85
    assert summary.attendance == 92.4
    assert summary.backlogs == 0
    assert summary.courses_completed == 1
    assert len(summary.courses) == 2


@pytest.mark.asyncio
async def test_auth_error_handling(mock_client):
    with pytest.raises(PlaceflowAuthError) as exc_info:
        await mock_client.get_student_profile("invalid_token")
    assert "Placeflow authentication failed" in str(exc_info.value)


@pytest.mark.asyncio
async def test_user_not_found_handling(mock_client):
    with pytest.raises(PlaceflowUserNotFound) as exc_info:
        await mock_client.get_student_profile("not_found_token")
    assert "Candidate record not found" in str(exc_info.value)


@pytest.mark.asyncio
async def test_server_error_handling(mock_client):
    with pytest.raises(PlaceflowUnavailable) as exc_info:
        await mock_client.get_student_profile("server_error_token")
    assert "Placeflow server returned error" in str(exc_info.value)


@pytest.mark.asyncio
async def test_network_unavailable_handling():
    # Connect to invalid port on non-existent host
    client = PlaceflowClient(base_url="http://127.0.0.1:59999", timeout=0.5)
    with pytest.raises(PlaceflowUnavailable) as exc_info:
        await client.get_student_profile("any_token")
    assert "Placeflow unreachable" in str(exc_info.value)


def test_rule_r3_no_write_methods():
    """Programmatically verify Rule R3: PlaceflowClient contains ZERO write methods."""
    methods = [
        name for name, _ in inspect.getmembers(PlaceflowClient, predicate=inspect.isfunction)
        if not name.startswith("_")
    ]
    for method_name in methods:
        assert not method_name.startswith(("create", "post", "put", "patch", "delete", "update", "write")), (
            f"Rule R3 Breach: Write method '{method_name}' found on PlaceflowClient!"
        )
