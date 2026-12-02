export interface IdentityLink {
  provider: string;
  external_id: string;
  linked_at: string;
  metadata: Record<string, any>;
}

export interface StudentSnapshot {
  id: string;
  placeflow_student_id: string;
  cgpa: number | null;
  department: string | null;
  graduation_year: number | null;
  skills: string[];
  snapshot_at: string;
}

export interface UserProfile {
  id: string;
  email: string;
  status: string;
  created_at: string;
  identity_links: IdentityLink[];
  latest_snapshot: StudentSnapshot | null;
}

export interface UserPreferences {
  target_roles: string[];
  target_locations: string[];
  min_salary: number | null;
  remote_only: boolean;
}

export interface MarketJob {
  id: string;
  source_name: string;
  title: string;
  company: string;
  location: string | null;
  description: string;
  salary_min: number | null;
  salary_max: number | null;
  salary_currency: string | null;
  remote: boolean;
  url: string;
  tags: string[];
  posted_at: string | null;
  town?: string | null;
  district?: string | null;
  pin_code?: string | null;
  location_confidence?: number | null;
}

export interface ScoreBreakdown {
  skill_score: number;
  role_score: number;
  location_score: number;
  salary_score: number;
  placement_likelihood?: number;
  likelihood_tier?: string;
  matched_skills: string[];
  missing_skills: string[];
  verbatim_evidence?: string[];
  salary_badge?: string;
}

export interface JobMatch {
  overall_score: number;
  explanation: string;
  breakdown: ScoreBreakdown;
  job: MarketJob;
}

export interface SavedJob {
  id: string;
  market_job_id: string;
  status: "saved" | "applied" | "interviewing" | "offered" | "rejected" | "archived";
  saved_at: string;
  notes: string | null;
  job: MarketJob;
  events_count: number;
}

export interface PipelineEvent {
  event_id: string;
  saved_job_id: string;
  job_title: string;
  company: string;
  from_status: string;
  to_status: string;
  note: string | null;
  timestamp: string;
}

export interface PipelineOverview {
  summary: Record<string, number>;
  stages: Record<string, any[]>;
  timeline: PipelineEvent[];
}

export interface SkillGapItem {
  skill: string;
  frequency: number;
  demand_pct: number;
}

export interface SkillsGapData {
  user_skills_count: number;
  target_roles: string[];
  jobs_analyzed: number;
  skill_gaps: SkillGapItem[];
}

export interface AdminStats {
  hub: {
    total_jobs: number;
    active_jobs: number;
    remote_jobs: number;
    stated_salaries_count: number;
    by_town: { town: string; count: number }[];
    by_company: { company: string; count: number }[];
    by_ats: { ats: string; count: number }[];
  };
  scrapers: {
    total_sources: number;
    active_sources: number;
    total_runs: number;
    success_runs: number;
    failed_runs: number;
    success_rate: number;
    total_jobs_ingested: number;
  };
  distribution: {
    total_students: number;
    total_jobs_distributed: number;
  };
}

export interface AdminSource {
  id: string;
  name: string;
  company_name: string;
  ats_type: string;
  company_slug: string;
  base_url: string;
  enabled: boolean;
  status: string;
  schedule_interval_minutes: number;
  last_success_at: string | null;
  last_failure_at: string | null;
  failure_count: number;
  jobs_count: number;
}

export interface AdminStudent {
  id: string;
  email: string;
  status: string;
  created_at: string;
  cgpa: number | null;
  department: string | null;
  skills: string[];
  target_locations: string[];
  target_roles: string[];
  remote_only: boolean;
  pipeline_count: number;
}

export interface DistributionHistoryItem {
  saved_job_id: string;
  student_email: string;
  job_id: string;
  title: string;
  company: string;
  town: string;
  status: string;
  saved_at: string;
  notes: string | null;
}

