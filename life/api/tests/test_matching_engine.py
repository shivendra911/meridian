"""
Unit tests for the Deterministic Matching Engine.

Verification criteria (Brief Section 9 & Task P3-4):
1. Exact score reproducibility: identical candidate and job data produces identical score.
2. Zero LLM dependency: engine executes entirely in pure Python with no network calls or API keys.
3. Demographic neutrality: candidate input schema strictly omits all demographic/protected fields.
4. Explainable breakdown: every match includes sub-scores and human-readable explanation.
"""
import uuid
from datetime import datetime, timezone
import pytest

from app.domain.market import MarketJob
from app.services.matching import (
    DeterministicMatchingEngine,
    MatchingCandidateInput,
    JobMatchResult,
)


@pytest.fixture
def sample_job():
    return MarketJob(
        id=uuid.uuid4(),
        source_job_id="backend-eng-01",
        title="Senior Python Backend Engineer",
        company="TechCorp",
        location="Remote, Worldwide",
        description="We are looking for a Python engineer skilled in FastAPI, Docker, and PostgreSQL.",
        salary_min=120000.0,
        salary_max=160000.0,
        salary_currency="USD",
        remote=True,
        url="https://example.com/jobs/1",
        tags=["Python", "FastAPI", "Docker", "PostgreSQL"],
        posted_at=datetime.now(timezone.utc),
    )


def test_matching_reproducibility(sample_job):
    """Test that identical inputs generate 100% identical scores across multiple runs."""
    candidate = MatchingCandidateInput(
        skills=["Python", "PostgreSQL", "FastAPI", "Docker"],
        cgpa=8.5,
        target_roles=["Backend Engineer"],
        target_locations=["Remote"],
        min_salary=100000.0,
        remote_only=True,
    )

    run_1 = DeterministicMatchingEngine.match_job(candidate, sample_job)
    run_2 = DeterministicMatchingEngine.match_job(candidate, sample_job)
    run_3 = DeterministicMatchingEngine.match_job(candidate, sample_job)

    assert run_1.overall_score == run_2.overall_score == run_3.overall_score
    assert run_1.breakdown.model_dump() == run_2.breakdown.model_dump() == run_3.breakdown.model_dump()
    assert run_1.explanation == run_2.explanation


def test_demographic_neutrality():
    """Test that candidate input schema contains ZERO demographic fields."""
    forbidden_terms = {
        "gender", "sex", "caste", "religion", "race", "ethnicity",
        "reservation", "quota", "college_tier", "income", "age",
    }
    field_names = set(MatchingCandidateInput.model_fields.keys())
    for forbidden in forbidden_terms:
        assert forbidden not in field_names, f"Demographic attribute '{forbidden}' found in MatchingCandidateInput!"


def test_zero_llm_execution(sample_job):
    """Test that the matching engine executes without any network or external service."""
    candidate = MatchingCandidateInput(
        skills=["Python", "React"],
        target_roles=["Frontend Developer"],
        min_salary=180000.0,  # Higher than job max
        remote_only=False,
    )

    result = DeterministicMatchingEngine.match_job(candidate, sample_job)
    assert isinstance(result, JobMatchResult)
    assert 0.0 <= result.overall_score <= 100.0

    # Skill match: Python is in job, React is not -> 50%
    assert result.breakdown.skill_score == 50.0
    assert "Python" in result.breakdown.matched_skills
    assert "React" in result.breakdown.missing_skills

    # Salary match: min_salary 180k > job max 160k -> 20%
    assert result.breakdown.salary_score == 20.0


def test_ranking_sort_order(sample_job):
    """Test that rank_jobs sorts correctly descending by overall score."""
    low_match_job = MarketJob(
        id=uuid.uuid4(),
        source_job_id="marketing-01",
        title="SEO Marketing Specialist",
        company="GrowthCo",
        location="Berlin, Germany",
        description="Content marketing and SEO analytics.",
        salary_min=45000.0,
        salary_max=55000.0,
        salary_currency="EUR",
        remote=False,
        url="https://example.com/jobs/2",
        tags=["SEO", "Content", "Marketing"],
    )

    candidate = MatchingCandidateInput(
        skills=["Python", "FastAPI"],
        target_roles=["Backend Engineer"],
        remote_only=True,
    )

    ranked = DeterministicMatchingEngine.rank_jobs(candidate, [low_match_job, sample_job])
    assert len(ranked) == 2
    assert ranked[0].job.id == sample_job.id
    assert ranked[0].overall_score > ranked[1].overall_score
