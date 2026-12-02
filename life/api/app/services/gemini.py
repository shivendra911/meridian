"""
Gemini API Service for Meridian Life Layer API.
Provides grounded AI job-fit explanations and skills-gap roadmaps via Google Gemini REST API,
with automatic deterministic fallback when GEMINI_API_KEY is unset or unavailable.
"""
import json
from typing import Any
import httpx
import structlog
from pydantic import BaseModel, Field

from app.core.config import settings

log = structlog.get_logger()

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"


class JobFitAnalysis(BaseModel):
    summary: str
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    actionable_next_step: str
    source: str = "deterministic_fallback"


class SkillsRoadmap(BaseModel):
    headline: str
    priority_steps: list[str] = Field(default_factory=list)
    source: str = "deterministic_fallback"


class MeridianGeminiService:
    """
    Async Gemini REST client for Meridian Life API.
    All outputs are grounded in verified candidate & job data; falls back
    deterministically if GEMINI_API_KEY is not configured or the API errors.
    """

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout: float | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self.api_key = api_key if api_key is not None else settings.GEMINI_API_KEY
        self.model = model or settings.GEMINI_MODEL
        self.timeout = timeout if timeout is not None else settings.GEMINI_TIMEOUT_SECONDS
        self._transport = transport

    def is_available(self) -> bool:
        return bool(self.api_key and self.api_key.strip())

    async def _call_gemini_json(self, prompt: str, max_tokens: int = 512) -> dict[str, Any] | None:
        if not self.is_available():
            return None

        url = f"{GEMINI_API_BASE}/models/{self.model}:generateContent"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.2,
                "maxOutputTokens": max_tokens,
                "responseMimeType": "application/json",
            },
        }
        try:
            client_kwargs: dict[str, Any] = {"timeout": self.timeout}
            if self._transport is not None:
                client_kwargs["transport"] = self._transport

            async with httpx.AsyncClient(**client_kwargs) as client:
                res = await client.post(url, params={"key": self.api_key}, json=payload)
                if res.status_code == 200:
                    data = res.json()
                    raw_text = (
                        data.get("candidates", [{}])[0]
                        .get("content", {})
                        .get("parts", [{}])[0]
                        .get("text", "{}")
                    )
                    return json.loads(raw_text)
                log.warning("meridian.gemini.http_error", status_code=res.status_code)
        except Exception as exc:
            log.warning("meridian.gemini.fallback", reason=str(exc))
        return None

    async def analyze_job_fit(
        self,
        *,
        candidate_skills: list[str],
        candidate_cgpa: float | None,
        target_roles: list[str],
        job_title: str,
        job_company: str,
        job_description: str,
        matched_skills: list[str],
        missing_skills: list[str],
        deterministic_score: float,
    ) -> JobFitAnalysis:
        """Analyze fit between a verified student snapshot and an open-market job."""
        prompt = (
            "You are a concise career advisor. Analyze the candidate's fit for this job using ONLY "
            "the provided facts (do NOT invent skills, projects, or requirements).\n"
            f"Candidate Skills: {', '.join(candidate_skills) or 'None listed'}\n"
            f"Candidate CGPA: {candidate_cgpa if candidate_cgpa is not None else 'Not provided'}\n"
            f"Target Roles: {', '.join(target_roles) or 'Not specified'}\n"
            f"Deterministic Match Score: {deterministic_score}/100\n"
            f"Matched Skills: {', '.join(matched_skills) or 'None'}\n"
            f"Missing Skills: {', '.join(missing_skills) or 'None'}\n"
            f"Job: {job_title} at {job_company}\n"
            f"Job Description:\n{job_description[:3000]}\n\n"
            "Return strict JSON with keys:\n"
            "- summary: 1-2 sentence factual fit summary\n"
            "- strengths: list of 1-3 short strings grounded in matched skills/profile\n"
            "- gaps: list of 0-3 short strings grounded in missing skills/JD\n"
            "- actionable_next_step: 1 concrete next step for the student"
        )

        parsed = await self._call_gemini_json(prompt, max_tokens=450)
        if parsed and isinstance(parsed.get("summary"), str):
            return JobFitAnalysis(
                summary=parsed["summary"],
                strengths=[str(s) for s in (parsed.get("strengths") or [])][:4],
                gaps=[str(g) for g in (parsed.get("gaps") or [])][:4],
                actionable_next_step=str(
                    parsed.get("actionable_next_step")
                    or "Review the job description requirements and tailor your resume."
                ),
                source=f"gemini:{self.model}",
            )

        # Deterministic fallback
        strengths = [f"Matched skill: {s}" for s in matched_skills[:3]]
        gaps = [f"Missing skill: {s}" for s in missing_skills[:3]]
        next_step = (
            f"Focus on {missing_skills[0]} before applying."
            if missing_skills
            else f"Your profile aligns well ({deterministic_score:.0f}/100); apply directly to {job_company}."
        )
        return JobFitAnalysis(
            summary=f"Deterministic fit score {deterministic_score:.0f}/100 for {job_title} at {job_company}.",
            strengths=strengths,
            gaps=gaps,
            actionable_next_step=next_step,
            source="deterministic_fallback",
        )

    async def generate_skills_roadmap(
        self,
        *,
        user_skills: list[str],
        target_roles: list[str],
        top_gaps: list[dict[str, Any]],
    ) -> SkillsRoadmap:
        """Generate a concise learning roadmap for the student's top market skill gaps."""
        gap_names = [g["skill"] for g in top_gaps[:5] if g.get("skill")]
        if not gap_names:
            return SkillsRoadmap(
                headline="No major skill gaps detected for your target roles.",
                priority_steps=["Keep building projects with your existing stack and apply to matched roles."],
                source="deterministic_fallback",
            )

        prompt = (
            "Create a concise upskilling roadmap using ONLY the provided skill gaps and target roles.\n"
            f"Current Skills: {', '.join(user_skills) or 'None listed'}\n"
            f"Target Roles: {', '.join(target_roles) or 'Software / Tech roles'}\n"
            f"Top Market Skill Gaps: {', '.join(gap_names)}\n\n"
            "Return strict JSON with keys:\n"
            "- headline: 1 short sentence summarizing focus\n"
            "- priority_steps: list of 3-4 concrete, ordered study/project steps"
        )

        parsed = await self._call_gemini_json(prompt, max_tokens=400)
        if parsed and isinstance(parsed.get("headline"), str):
            steps = [str(s) for s in (parsed.get("priority_steps") or [])][:5]
            if steps:
                return SkillsRoadmap(
                    headline=parsed["headline"],
                    priority_steps=steps,
                    source=f"gemini:{self.model}",
                )

        return SkillsRoadmap(
            headline=f"Top market gaps for your target roles: {', '.join(gap_names[:3])}.",
            priority_steps=[f"Learn and build a mini-project using {skill}." for skill in gap_names[:4]],
            source="deterministic_fallback",
        )
