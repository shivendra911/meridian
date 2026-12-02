"""Tests for Meridian Life API Gemini service and AI status endpoint."""
import json
import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.gemini import MeridianGeminiService


@pytest.mark.asyncio
async def test_meridian_gemini_fallback_when_no_key():
    svc = MeridianGeminiService(api_key="")
    assert not svc.is_available()

    fit = await svc.analyze_job_fit(
        candidate_skills=["Python", "FastAPI"],
        candidate_cgpa=8.5,
        target_roles=["Backend Engineer"],
        job_title="Backend Engineer",
        job_company="Acme",
        job_description="Looking for Python, FastAPI, and Docker skills.",
        matched_skills=["Python", "FastAPI"],
        missing_skills=["Docker"],
        deterministic_score=82.5,
    )
    assert fit.source == "deterministic_fallback"
    assert "82" in fit.summary or "83" in fit.summary
    assert any("Python" in s for s in fit.strengths)
    assert any("Docker" in g for g in fit.gaps)


@pytest.mark.asyncio
async def test_meridian_gemini_job_fit_and_roadmap_mocked():
    def handler(request: httpx.Request) -> httpx.Response:
        body_text = json.loads(request.content.decode())["contents"][0]["parts"][0]["text"]
        if "upskilling roadmap" in body_text:
            payload = {
                "headline": "Prioritize Docker and Kubernetes for backend readiness.",
                "priority_steps": [
                    "Containerize a FastAPI app with Docker.",
                    "Deploy a multi-container service with Compose.",
                ],
            }
        else:
            payload = {
                "summary": "Strong backend match on Python and FastAPI.",
                "strengths": ["Python", "FastAPI"],
                "gaps": ["Docker"],
                "actionable_next_step": "Build a small containerized FastAPI service.",
            }
        return httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": json.dumps(payload)}]}}]},
        )

    svc = MeridianGeminiService(
        api_key="test-key",
        model="gemini-2.5-flash",
        transport=httpx.MockTransport(handler),
    )
    fit = await svc.analyze_job_fit(
        candidate_skills=["Python", "FastAPI"],
        candidate_cgpa=8.5,
        target_roles=["Backend Engineer"],
        job_title="Backend Engineer",
        job_company="Acme",
        job_description="Looking for Python, FastAPI, and Docker skills.",
        matched_skills=["Python", "FastAPI"],
        missing_skills=["Docker"],
        deterministic_score=82.5,
    )
    assert fit.source == "gemini:gemini-2.5-flash"
    assert "Python" in fit.summary

    roadmap = await svc.generate_skills_roadmap(
        user_skills=["Python", "FastAPI"],
        target_roles=["Backend Engineer"],
        top_gaps=[{"skill": "Docker", "frequency": 10}],
    )
    assert roadmap.source == "gemini:gemini-2.5-flash"
    assert len(roadmap.priority_steps) == 2


def test_ai_status_endpoint():
    with TestClient(app) as client:
        res = client.get("/api/v1/ai/status")
        assert res.status_code == 200
        data = res.json()
        assert "gemini_enabled" in data
        assert data["fallback"] == "deterministic_fallback"
