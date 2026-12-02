import {
  UserProfile,
  UserPreferences,
  JobMatch,
  SavedJob,
  PipelineOverview,
  SkillsGapData,
  MarketJob,
  AdminStats,
  AdminSource,
  AdminStudent,
  DistributionHistoryItem,
} from "../types";

const API_BASE = "/api/v1";

class LifeApiClient {
  private token: string | null = null;

  constructor() {
    this.token = localStorage.getItem("meridian_life_token");
  }

  setToken(token: string | null) {
    this.token = token;
    if (token) {
      localStorage.setItem("meridian_life_token", token);
    } else {
      localStorage.removeItem("meridian_life_token");
    }
  }

  getToken(): string | null {
    return this.token;
  }

  private async request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
      ...(options.headers as Record<string, string>),
    };

    if (this.token) {
      headers["Authorization"] = `Bearer ${this.token}`;
    }

    const res = await fetch(`${API_BASE}${endpoint}`, {
      ...options,
      headers,
    });

    if (!res.ok) {
      let errDetail = "API Request Failed";
      try {
        const errJson = await res.json();
        errDetail = errJson.error?.message || errJson.detail || res.statusText;
      } catch {}
      throw new Error(errDetail);
    }

    return res.json();
  }

  // Auth
  async register(email: string, password: string): Promise<{ access_token: string; life_user_id: string }> {
    const res = await this.request<{ access_token: string; life_user_id: string }>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    this.setToken(res.access_token);
    return res;
  }

  async login(email: string, password: string): Promise<{ access_token: string; life_user_id: string }> {
    const res = await this.request<{ access_token: string; life_user_id: string }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    this.setToken(res.access_token);
    return res;
  }

  logout() {
    this.setToken(null);
  }

  async linkPlaceflow(placeflowToken: string): Promise<any> {
    return this.request("/auth/link/placeflow", {
      method: "POST",
      body: JSON.stringify({ placeflow_token: placeflowToken }),
    });
  }

  // Profile & Preferences
  async getProfile(): Promise<UserProfile> {
    return this.request<UserProfile>("/me/profile");
  }

  async getMe(): Promise<UserProfile> {
    return this.getProfile();
  }

  async getPreferences(): Promise<UserPreferences> {
    return this.request<UserPreferences>("/me/preferences");
  }

  async updatePreferences(prefs: UserPreferences): Promise<any> {
    return this.request("/me/preferences", {
      method: "PUT",
      body: JSON.stringify(prefs),
    });
  }

  // Market & Matches
  async getMatchingJobs(limit = 50, location?: string): Promise<JobMatch[]> {
    let url = `/market/match?limit=${limit}`;
    if (location && location !== "all") {
      url += `&location=${encodeURIComponent(location)}`;
    }
    return this.request<JobMatch[]>(url);
  }

  async getMarketJobs(skip = 0, limit = 20, remoteOnly = false): Promise<MarketJob[]> {
    return this.request<MarketJob[]>(`/market/jobs?skip=${skip}&limit=${limit}&remote_only=${remoteOnly}`);
  }

  // Saved Jobs & Pipeline
  async getSavedJobs(): Promise<SavedJob[]> {
    return this.request<SavedJob[]>("/me/saved-jobs");
  }

  async saveJob(marketJobId: string, notes?: string): Promise<any> {
    return this.request("/me/saved-jobs", {
      method: "POST",
      body: JSON.stringify({ market_job_id: marketJobId, notes }),
    });
  }

  async updateSavedJobStatus(savedJobId: string, status: string, notes?: string): Promise<any> {
    return this.request(`/me/saved-jobs/${savedJobId}`, {
      method: "PATCH",
      body: JSON.stringify({ status, notes }),
    });
  }

  async getPipeline(): Promise<PipelineOverview> {
    return this.request<PipelineOverview>("/me/pipeline");
  }

  async getSkillsGap(): Promise<SkillsGapData> {
    return this.request<SkillsGapData>("/me/skills-gap");
  }

  // On-Demand Ingestion
  async scrapeCareerUrl(url: string, company_name?: string, town?: string): Promise<any> {
    return this.request("/market/scrape-url", {
      method: "POST",
      body: JSON.stringify({ url, company_name, town }),
    });
  }

  // Privacy & Consent
  async recordConsent(purpose: string, status: "granted" | "withdrawn"): Promise<any> {
    return this.request("/me/consent", {
      method: "POST",
      body: JSON.stringify({ purpose, status }),
    });
  }

  async exportData(): Promise<any> {
    return this.request("/me/export", {
      method: "POST",
    });
  }

  async deleteAccount(): Promise<any> {
    const res = await this.request("/me", {
      method: "DELETE",
    });
    this.logout();
    return res;
  }

  // ==========================================
  // Admin Control Hub & Scraper Redistribution
  // ==========================================
  async getAdminStats(): Promise<AdminStats> {
    return this.request<AdminStats>("/admin/hub/stats");
  }

  async getAdminSources(): Promise<AdminSource[]> {
    return this.request<AdminSource[]>("/admin/sources");
  }

  async createAdminSource(data: {
    name: string;
    company_name: string;
    ats_type: string;
    company_slug: string;
    base_url: string;
    schedule_interval_minutes: number;
  }): Promise<any> {
    return this.request("/admin/sources", {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  async triggerAdminSource(sourceName: string): Promise<any> {
    return this.request(`/admin/sources/${sourceName}/trigger`, {
      method: "POST",
    });
  }

  async toggleAdminSource(sourceName: string, enabled: boolean): Promise<any> {
    return this.request(`/admin/sources/${sourceName}/toggle`, {
      method: "PATCH",
      body: JSON.stringify({ enabled }),
    });
  }

  async deleteAdminSource(sourceName: string): Promise<any> {
    return this.request(`/admin/sources/${sourceName}`, {
      method: "DELETE",
    });
  }

  async getAdminSourceLogs(limit = 20): Promise<any[]> {
    return this.request<any[]>(`/admin/sources/logs?limit=${limit}`);
  }

  async getAdminHubJobs(params: {
    q?: string;
    company?: string;
    town?: string;
    remote_only?: boolean;
    skip?: number;
    limit?: number;
  } = {}): Promise<MarketJob[]> {
    const qParams = new URLSearchParams();
    if (params.q) qParams.set("q", params.q);
    if (params.company) qParams.set("company", params.company);
    if (params.town) qParams.set("town", params.town);
    if (params.remote_only) qParams.set("remote_only", "true");
    if (params.skip !== undefined) qParams.set("skip", String(params.skip));
    if (params.limit !== undefined) qParams.set("limit", String(params.limit));
    const qs = qParams.toString();
    return this.request<MarketJob[]>(`/admin/hub/jobs${qs ? `?${qs}` : ""}`);
  }

  async deleteAdminHubJob(jobId: string): Promise<any> {
    return this.request(`/admin/hub/jobs/${jobId}`, {
      method: "DELETE",
    });
  }

  async getAdminStudents(): Promise<AdminStudent[]> {
    return this.request<AdminStudent[]>("/admin/students");
  }

  async getAdminStudentMatches(userId: string): Promise<any> {
    return this.request<any>(`/admin/students/${userId}/matches`);
  }

  async pushJobToStudent(userId: string, marketJobId: string, notes?: string, status?: string): Promise<any> {
    return this.request(`/admin/students/${userId}/push`, {
      method: "POST",
      body: JSON.stringify({ market_job_id: marketJobId, notes, status: status || "saved" }),
    });
  }

  async broadcastPushToStudents(params: { min_likelihood?: number; max_jobs_per_student?: number } = {}): Promise<any> {
    return this.request("/admin/push/broadcast", {
      method: "POST",
      body: JSON.stringify({
        min_likelihood: params.min_likelihood ?? 35.0,
        max_jobs_per_student: params.max_jobs_per_student ?? 3,
      }),
    });
  }

  async getDistributionHistory(): Promise<DistributionHistoryItem[]> {
    return this.request<DistributionHistoryItem[]>("/admin/distribution/history");
  }
}

export const api = new LifeApiClient();
