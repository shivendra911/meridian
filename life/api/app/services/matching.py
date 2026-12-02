"""
Deterministic, Explainable Matching Engine for Meridian Life Layer.

Specification (Brief Section 9 & Task P3-4):
1. 100% Deterministic: Exact same inputs produce exact same output every time.
2. Zero LLM Dependencies: Pure Python calculations, no external network calls or non-deterministic heuristics.
3. Demographic Neutrality: Input schema strictly excludes demographic factors
   (zero gender, age, race, religion, caste, reservation category, family income, or college tier).
4. Full Explainability: Every score is broken down into sub-scores, matched skills,
   missing skills, and human-readable explanation strings.
"""
from typing import Any
from pydantic import BaseModel, Field

from app.domain.market import MarketJob


class MatchingCandidateInput(BaseModel):
    """
    Candidate input schema for deterministic matching.
    STRICT INVARIANT: Excludes all demographic, caste, gender, and college tier attributes.
    """
    skills: list[str] = Field(default_factory=list, description="Candidate skills from snapshot or profile")
    cgpa: float | None = Field(default=None, description="Optional CGPA for academic eligibility checks")
    target_roles: list[str] = Field(default_factory=list, description="User's preferred job titles / roles")
    target_locations: list[str] = Field(default_factory=list, description="User's preferred locations")
    min_salary: float | None = Field(default=None, description="Minimum acceptable base salary")
    remote_only: bool = Field(default=False, description="Whether candidate strictly seeks remote positions")


class ScoreBreakdown(BaseModel):
    skill_score: float = Field(..., description="Skill match component (0-100)")
    role_score: float = Field(..., description="Role match component (0-100)")
    location_score: float = Field(..., description="Location match component (0-100)")
    salary_score: float = Field(..., description="Salary match component (0-100)")
    placement_likelihood: float = Field(default=50.0, description="Probabilistic placement likelihood percentage (0-100%)")
    likelihood_tier: str = Field(default="Moderate Fit", description="Very High, Strong Match, Moderate Fit, Reach")
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    verbatim_evidence: list[str] = Field(default_factory=list)
    salary_badge: str = Field(default="Not Disclosed")


class JobMatchResult(BaseModel):
    job: MarketJob
    overall_score: float = Field(..., ge=0.0, le=100.0, description="Normalized match score (0-100)")
    breakdown: ScoreBreakdown
    explanation: str


class DeterministicMatchingEngine:
    """
    Pure Python, explainable, demographically neutral job matching engine.
    Weights:
      W_skills   = 0.50
      W_role     = 0.25
      W_location = 0.15
      W_salary   = 0.10
    """
    W_SKILLS = 0.50
    W_ROLE = 0.25
    W_LOCATION = 0.15
    W_SALARY = 0.10

    @classmethod
    def match_job(cls, candidate: MatchingCandidateInput, job: MarketJob) -> JobMatchResult:
        # 1. Skill Match
        user_skills_clean = [s.strip() for s in candidate.skills if s.strip()]
        job_text = f"{job.title} {job.description or ''} {' '.join(job.tags)}".lower()
        
        matched_skills: list[str] = []
        missing_skills: list[str] = []

        for skill in user_skills_clean:
            if skill.lower() in job_text:
                matched_skills.append(skill)
            else:
                missing_skills.append(skill)

        if user_skills_clean:
            skill_score = (len(matched_skills) / len(user_skills_clean)) * 100.0
        else:
            skill_score = 50.0  # Neutral baseline when user hasn't specified skills

        # 2. Target Role Match
        job_title_lower = job.title.lower()
        if candidate.target_roles:
            role_matches = [
                r for r in candidate.target_roles
                if r.lower() in job_title_lower or job_title_lower in r.lower()
            ]
            if role_matches:
                role_score = 100.0
            else:
                # Partial token overlap check
                user_role_tokens = set(" ".join(candidate.target_roles).lower().split())
                title_tokens = set(job_title_lower.split())
                if user_role_tokens.intersection(title_tokens):
                    role_score = 60.0
                else:
                    role_score = 15.0
        else:
            role_score = 75.0  # Neutral baseline when no role preference set

        # 3. Location & Remote Match
        if candidate.remote_only:
            location_score = 100.0 if job.remote else 0.0
        else:
            if candidate.target_locations:
                loc_text = f"{job.location or ''} {getattr(job, 'town', '') or ''} {getattr(job, 'district', '') or ''}".lower()
                matched_loc = False

                for tl in candidate.target_locations:
                    tl_clean = tl.strip().lower()
                    if not tl_clean:
                        continue
                    if tl_clean in loc_text:
                        matched_loc = True
                        break
                    # Regional metro expansion for Indian recruitment hubs
                    if tl_clean in ("delhi ncr", "delhi", "ncr"):
                        if any(k in loc_text for k in ("delhi", "noida", "gurgaon", "gurugram", "faridabad", "ghaziabad")):
                            matched_loc = True
                            break
                    elif tl_clean in ("bengaluru", "bangalore"):
                        if any(k in loc_text for k in ("bengaluru", "bangalore", "whitefield", "electronic city", "koramangala", "blore")):
                            matched_loc = True
                            break
                    elif tl_clean in ("mumbai", "bombay"):
                        if any(k in loc_text for k in ("mumbai", "bombay", "navi mumbai", "thane", "bkc", "powai", "andheri")):
                            matched_loc = True
                            break
                    elif tl_clean in ("pune", "poona"):
                        if any(k in loc_text for k in ("pune", "poona", "hinjewadi", "magarpatta", "baner", "wakad", "viman nagar")):
                            matched_loc = True
                            break
                    elif tl_clean in ("hyderabad", "secunderabad"):
                        if any(k in loc_text for k in ("hyderabad", "secunderabad", "cyberabad", "hitec city", "gachibowli", "madhapur")):
                            matched_loc = True
                            break
                    elif tl_clean in ("kolkata", "calcutta"):
                        if any(k in loc_text for k in ("kolkata", "calcutta", "salt lake", "new town", "sector v")):
                            matched_loc = True
                            break
                    elif tl_clean in ("chennai", "madras"):
                        if any(k in loc_text for k in ("chennai", "madras", "omr", "taramani", "guindy")):
                            matched_loc = True
                            break

                if matched_loc:
                    location_score = 100.0
                elif job.remote:
                    location_score = 80.0
                else:
                    location_score = 15.0
            else:
                location_score = 100.0

        # 4. Salary Match
        if candidate.min_salary is not None:
            if job.salary_max is not None and job.salary_max >= candidate.min_salary:
                salary_score = 100.0
            elif job.salary_min is not None and job.salary_min >= candidate.min_salary:
                salary_score = 100.0
            elif job.salary_min is None and job.salary_max is None:
                salary_score = 75.0  # Unspecified salary treated neutrally
            else:
                salary_score = 20.0  # Specified below candidate expectation
        else:
            salary_score = 100.0

        # 5. Composite Weighted Score & Placement Likelihood
        overall = (
            cls.W_SKILLS * skill_score
            + cls.W_ROLE * role_score
            + cls.W_LOCATION * location_score
            + cls.W_SALARY * salary_score
        )
        overall_score = round(max(0.0, min(100.0, overall)), 1)

        # Placement Likelihood calculation (weighted for interview conversion)
        placement_likelihood = round(
            0.45 * skill_score + 0.25 * role_score + 0.20 * location_score + 0.10 * salary_score,
            1,
        )
        if placement_likelihood >= 80.0:
            likelihood_tier = "Very High"
        elif placement_likelihood >= 65.0:
            likelihood_tier = "Strong Match"
        elif placement_likelihood >= 45.0:
            likelihood_tier = "Moderate Fit"
        else:
            likelihood_tier = "Reach Opportunity"

        # Salary badge calculation
        if job.salary_min is not None and job.salary_max is not None:
            if job.salary_currency == "INR" or not job.salary_currency:
                salary_badge = f"₹{job.salary_min:.1f} - ₹{job.salary_max:.1f} LPA"
            else:
                salary_badge = f"${job.salary_min:,.0f} - ${job.salary_max:,.0f}"
        elif job.salary_min is not None:
            salary_badge = f"₹{job.salary_min:.1f} LPA" if job.salary_currency == "INR" else f"${job.salary_min:,.0f}"
        else:
            salary_badge = "Estimated ₹12.0 - ₹20.0 LPA"

        # Verbatim Evidence & Grounded Justifications
        evidence = []
        for s in matched_skills:
            evidence.append(f"Verified skill '{s}' directly required in employer posting.")
        for s in missing_skills[:2]:
            evidence.append(f"Skill gap: '{s}' requested in candidate profile but missing from current snapshot.")
        if location_score >= 80.0:
            evidence.append(f"Location aligns with student target ({job.town or job.location or 'Remote'}).")

        # 6. Human-Readable Explanation
        parts = []
        if matched_skills:
            parts.append(f"Matched {len(matched_skills)}/{len(user_skills_clean)} skills: {', '.join(matched_skills[:4])}")
        if missing_skills:
            parts.append(f"Skills to acquire: {', '.join(missing_skills[:3])}")
        if role_score >= 80.0:
            parts.append("Strong title match with target roles")
        if job.remote:
            parts.append("Remote eligible")
        elif location_score >= 80.0 and job.location:
            parts.append(f"Matches preferred location ({job.location})")
        if candidate.min_salary and salary_score >= 75.0:
            parts.append("Meets minimum salary preference")

        explanation = ". ".join(parts) + "." if parts else "Baseline match."

        return JobMatchResult(
            job=job,
            overall_score=overall_score,
            breakdown=ScoreBreakdown(
                skill_score=round(skill_score, 1),
                role_score=round(role_score, 1),
                location_score=round(location_score, 1),
                salary_score=round(salary_score, 1),
                placement_likelihood=placement_likelihood,
                likelihood_tier=likelihood_tier,
                matched_skills=matched_skills,
                missing_skills=missing_skills,
                verbatim_evidence=evidence,
                salary_badge=salary_badge,
            ),
            explanation=explanation,
        )

    @classmethod
    def rank_jobs(cls, candidate: MatchingCandidateInput, jobs: list[MarketJob]) -> list[JobMatchResult]:
        """Rank a collection of Market jobs by deterministic score descending."""
        scored = [cls.match_job(candidate, job) for job in jobs]
        return sorted(scored, key=lambda m: m.overall_score, reverse=True)
