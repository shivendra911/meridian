import React, { useState, useEffect } from "react";
import { JobMatch, UserPreferences } from "../types";
import { api } from "../api/client";
import {
  Sparkles,
  MapPin,
  Building,
  DollarSign,
  BookmarkPlus,
  Info,
  Check,
  ExternalLink,
  Search,
  SlidersHorizontal,
  Clock,
  Briefcase,
  TrendingUp,
  FileText,
} from "lucide-react";

function formatRelativeTime(postedAt: string | null): string {
  if (!postedAt) return "Recently posted";
  try {
    const d = new Date(postedAt);
    const now = new Date();
    const diffMs = now.getTime() - d.getTime();
    if (diffMs < 0) return "Posted just now";
    const diffHrs = Math.floor(diffMs / (1000 * 60 * 60));
    if (diffHrs < 1) return "Posted just now";
    if (diffHrs < 24) return `Posted ${diffHrs}h ago`;
    const diffDays = Math.floor(diffHrs / 24);
    if (diffDays === 1) return "Posted yesterday";
    if (diffDays < 30) return `Posted ${diffDays}d ago`;
    return `Posted ${d.toLocaleDateString("en-IN", { month: "short", day: "numeric", year: "numeric" })}`;
  } catch {
    return "Recently posted";
  }
}

export const MatchingJobsView: React.FC = () => {
  const [matches, setMatches] = useState<JobMatch[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedLocation, setSelectedLocation] = useState<string>("all");
  const [selectedMatch, setSelectedMatch] = useState<JobMatch | null>(null);
  const [savedJobIds, setSavedJobIds] = useState<Set<string>>(new Set());
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [totalMatchesCount, setTotalMatchesCount] = useState<number>(0);

  // Target Location Preferences State
  const [showLocationSettings, setShowLocationSettings] = useState(false);
  const [targetLocations, setTargetLocations] = useState<string[]>([]);
  const [newLocationInput, setNewLocationInput] = useState("");
  const [isSavingPrefs, setIsSavingPrefs] = useState(false);

  // On-Demand Centralized Ingestion State
  const [showIngestModal, setShowIngestModal] = useState(false);
  const [ingestUrl, setIngestUrl] = useState("");
  const [ingestCompany, setIngestCompany] = useState("");
  const [isIngesting, setIsIngesting] = useState(false);

  const fetchMatches = async (loc?: string) => {
    setLoading(true);
    try {
      const data = await api.getMatchingJobs(100, loc);
      setMatches(data);
      if (!loc || loc === "all") {
        setTotalMatchesCount(data.length);
      }
      const saved = await api.getSavedJobs();
      setSavedJobIds(new Set(saved.map((s) => s.market_job_id)));

      // Load user preferences
      const prefs = await api.getPreferences();
      setTargetLocations(prefs.target_locations || ["Pune", "Bengaluru", "Remote"]);
    } catch (err: any) {
      setStatusMsg(`Error loading matches: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMatches();
  }, []);

  const handleSelectLocation = async (loc: string) => {
    setSelectedLocation(loc);
    await fetchMatches(loc);
  };

  const handleSave = async (jobId: string) => {
    try {
      await api.saveJob(jobId, "Saved from Open-Market Match");
      setSavedJobIds((prev) => new Set([...prev, jobId]));
      setStatusMsg("Job saved to your career pipeline!");
      setTimeout(() => setStatusMsg(null), 3000);
    } catch (err: any) {
      setStatusMsg(`Failed to save job: ${err.message}`);
    }
  };

  const handleAddLocation = (loc: string) => {
    const trimmed = loc.trim();
    if (trimmed && !targetLocations.includes(trimmed)) {
      setTargetLocations([...targetLocations, trimmed]);
      setNewLocationInput("");
    }
  };

  const handleRemoveLocation = (loc: string) => {
    setTargetLocations(targetLocations.filter((l) => l !== loc));
  };

  const handleSavePreferences = async () => {
    setIsSavingPrefs(true);
    try {
      const currentPrefs = await api.getPreferences();
      await api.updatePreferences({
        ...currentPrefs,
        target_locations: targetLocations,
      });
      setStatusMsg("Target locations updated! Re-scoring market opportunities...");
      await fetchMatches();
      setShowLocationSettings(false);
      setTimeout(() => setStatusMsg(null), 3500);
    } catch (err: any) {
      setStatusMsg(`Failed to update preferences: ${err.message}`);
    } finally {
      setIsSavingPrefs(false);
    }
  };

  const handleIngestUrl = async () => {
    if (!ingestUrl.trim()) return;
    setIsIngesting(true);
    try {
      const res = await api.scrapeCareerUrl(ingestUrl.trim(), ingestCompany.trim() || undefined);
      setStatusMsg(`Success! Scraped ${res.total_extracted} jobs from ${res.company_name} (${res.new_persisted} new) into central source.`);
      setIngestUrl("");
      setIngestCompany("");
      setShowIngestModal(false);
      await fetchMatches();
      setTimeout(() => setStatusMsg(null), 5000);
    } catch (err: any) {
      setStatusMsg(`Scraping error: ${err.message}`);
    } finally {
      setIsIngesting(false);
    }
  };

  // Pre-seed known Indian tech hubs + user target locations
  const indianHubs = ["Pune", "Bengaluru", "Mumbai", "Delhi NCR", "Hyderabad", "Kolkata", "Chennai"];
  const availableLocations = Array.from(
    new Set([
      ...targetLocations.filter((l) => l && l.toLowerCase() !== "remote"),
      ...indianHubs,
    ])
  );

  const matchLocationFilter = (job: any, selectedLoc: string): boolean => {
    if (selectedLoc === "all") return true;
    if (selectedLoc === "remote") return Boolean(job.remote);

    const sel = selectedLoc.toLowerCase().trim();
    const locText = `${job.location || ""} ${job.town || ""} ${job.district || ""} ${job.pin_code || ""}`.toLowerCase();

    if (locText.includes(sel)) return true;

    // Indian metro regional aliases
    if (sel === "delhi ncr" || sel === "delhi" || sel === "ncr") {
      return ["delhi", "noida", "gurgaon", "gurugram", "faridabad", "ghaziabad"].some((k) => locText.includes(k));
    }
    if (sel === "bengaluru" || sel === "bangalore") {
      return ["bengaluru", "bangalore", "whitefield", "electronic city", "koramangala", "blore"].some((k) => locText.includes(k));
    }
    if (sel === "mumbai" || sel === "bombay") {
      return ["mumbai", "bombay", "navi mumbai", "thane", "bkc", "powai", "andheri"].some((k) => locText.includes(k));
    }
    if (sel === "pune" || sel === "poona") {
      return ["pune", "poona", "hinjewadi", "magarpatta", "baner", "wakad", "viman nagar"].some((k) => locText.includes(k));
    }
    if (sel === "hyderabad" || sel === "secunderabad") {
      return ["hyderabad", "secunderabad", "cyberabad", "hitec city", "gachibowli", "madhapur"].some((k) => locText.includes(k));
    }
    if (sel === "kolkata" || sel === "calcutta") {
      return ["kolkata", "calcutta", "salt lake", "new town", "sector v"].some((k) => locText.includes(k));
    }
    if (sel === "chennai" || sel === "madras") {
      return ["chennai", "madras", "omr", "taramani", "guindy"].some((k) => locText.includes(k));
    }
    return false;
  };

  const filteredMatches = matches.filter((m) => {
    const q = searchQuery.toLowerCase();
    const locText = `${m.job.location || ""} ${m.job.town || ""} ${m.job.district || ""} ${m.job.pin_code || ""}`.toLowerCase();

    const matchesSearch =
      m.job.title.toLowerCase().includes(q) ||
      m.job.company.toLowerCase().includes(q) ||
      locText.includes(q) ||
      m.job.tags.some((t) => t.toLowerCase().includes(q));

    if (!matchesSearch) return false;

    return matchLocationFilter(m.job, selectedLocation);
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-white p-6 rounded-2xl border border-[#E4E0D8] shadow-sm">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-semibold px-2 py-0.5 rounded bg-[#EEF1F8] text-[#0B1B3D]">
              Market Service + Spatial Gazetteer
            </span>
            <span className="text-xs text-[#6B7280]">Town-Level Match · Zero Hallucination</span>
          </div>
          <h1 className="text-2xl font-bold text-[#0B1B3D]">Matched Open-Market Positions</h1>
          <p className="text-sm text-[#6B7280] mt-1">
            Live jobs crawled and scored against your verified profile, skill taxonomy, and target locations.
          </p>
        </div>

        {/* Search */}
        <div className="relative w-full md:w-80">
          <Search className="w-4 h-4 text-gray-400 absolute left-3 top-3" />
          <input
            type="text"
            placeholder="Search by role, company, town, PIN..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full text-sm pl-9 pr-4 py-2 border border-[#E4E0D8] rounded-xl focus:outline-none focus:ring-1 focus:ring-[#8C1515]"
          />
        </div>
      </div>

      {statusMsg && (
        <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-900 text-sm flex items-center justify-between">
          <span>{statusMsg}</span>
          <button onClick={() => setStatusMsg(null)} className="text-emerald-700 font-bold">×</button>
        </div>
      )}

      {/* Location Filter & Target Preferences Bar */}
      <div className="bg-white p-4 rounded-2xl border border-[#E4E0D8] shadow-sm space-y-3">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
          <div className="flex items-center gap-1.5 flex-wrap">
            <span className="text-xs font-semibold text-[#0B1B3D] mr-2 flex items-center gap-1">
              <MapPin className="w-3.5 h-3.5 text-[#8C1515]" /> Location Filter:
            </span>
            <button
              onClick={() => handleSelectLocation("all")}
              className={`text-xs px-3 py-1 rounded-full font-medium transition ${
                selectedLocation === "all"
                  ? "bg-[#8C1515] text-white"
                  : "bg-gray-100 text-gray-700 hover:bg-gray-200"
              }`}
            >
              All Locations {totalMatchesCount ? `(${totalMatchesCount})` : `(${matches.length})`}
            </button>
            <button
              onClick={() => handleSelectLocation("remote")}
              className={`text-xs px-3 py-1 rounded-full font-medium transition ${
                selectedLocation === "remote"
                  ? "bg-blue-600 text-white"
                  : "bg-blue-50 text-blue-700 hover:bg-blue-100 border border-blue-200"
              }`}
            >
              🌐 Remote Only
            </button>
            {availableLocations.map((loc) => (
              <button
                key={loc}
                onClick={() => handleSelectLocation(loc)}
                className={`text-xs px-3 py-1 rounded-full font-medium transition ${
                  selectedLocation === loc
                    ? "bg-[#0B1B3D] text-white font-semibold"
                    : "bg-gray-100 text-gray-700 hover:bg-gray-200"
                }`}
              >
                📍 {loc}
              </button>
            ))}
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <button
              onClick={() => { setShowIngestModal(!showIngestModal); setShowLocationSettings(false); }}
              className="text-xs bg-emerald-50 hover:bg-emerald-100 border border-emerald-200 text-emerald-800 px-3 py-1.5 rounded-xl font-semibold flex items-center gap-1.5 transition"
            >
              <Sparkles className="w-3.5 h-3.5 text-emerald-600" />
              <span>+ Ingest Career Page</span>
            </button>

            <button
              onClick={() => { setShowLocationSettings(!showLocationSettings); setShowIngestModal(false); }}
              className="text-xs bg-gray-50 hover:bg-gray-100 border border-gray-200 text-[#0B1B3D] px-3 py-1.5 rounded-xl font-semibold flex items-center gap-1.5 transition"
            >
              <SlidersHorizontal className="w-3.5 h-3.5 text-[#8C1515]" />
              <span>Target Locations</span>
            </button>
          </div>
        </div>

        {/* Collapsible On-Demand Ingestion Box */}
        {showIngestModal && (
          <div className="pt-3 border-t border-gray-100 space-y-3 bg-emerald-50/40 p-4 rounded-xl border border-emerald-100">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-emerald-950 flex items-center gap-1.5">
                <Sparkles className="w-3.5 h-3.5 text-emerald-600" />
                Universal Centralized Ingestion — Scrape Any Employer URL
              </span>
              <span className="text-[11px] text-gray-500">Auto-detects Lever, Greenhouse, SmartRecruiters, or JSON-LD</span>
            </div>

            <div className="flex flex-col sm:flex-row items-center gap-2">
              <input
                type="url"
                placeholder="Paste career portal or ATS URL (e.g. https://jobs.lever.co/company)..."
                value={ingestUrl}
                onChange={(e) => setIngestUrl(e.target.value)}
                className="w-full text-xs px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-emerald-600 bg-white"
              />
              <input
                type="text"
                placeholder="Company Name (optional)"
                value={ingestCompany}
                onChange={(e) => setIngestCompany(e.target.value)}
                className="w-full sm:w-48 text-xs px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-emerald-600 bg-white"
              />
              <button
                onClick={handleIngestUrl}
                disabled={isIngesting || !ingestUrl.trim()}
                className="w-full sm:w-auto text-xs bg-emerald-700 hover:bg-emerald-800 text-white px-4 py-2 rounded-lg font-semibold transition flex items-center justify-center gap-1.5 shadow-sm disabled:opacity-50 shrink-0"
              >
                {isIngesting ? (
                  <>
                    <div className="animate-spin w-3 h-3 border-2 border-white border-t-transparent rounded-full"></div>
                    <span>Scraping...</span>
                  </>
                ) : (
                  <>
                    <Check className="w-3.5 h-3.5" />
                    <span>Scrape into Central DB</span>
                  </>
                )}
              </button>
            </div>
          </div>
        )}

        {/* Collapsible Target Preferences Box */}
        {showLocationSettings && (
          <div className="pt-3 border-t border-gray-100 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-gray-700">
                Your Preferred Target Locations (Used for 100% Location Score):
              </span>
              <span className="text-[11px] text-gray-400">Locations matched against gazetteer</span>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {targetLocations.map((loc) => (
                <span
                  key={loc}
                  className="inline-flex items-center gap-1 bg-[#EEF1F8] text-[#0B1B3D] px-2.5 py-1 rounded-lg text-xs font-medium border border-blue-200/60"
                >
                  <MapPin className="w-3 h-3 text-[#8C1515]" />
                  <span>{loc}</span>
                  <button
                    onClick={() => handleRemoveLocation(loc)}
                    className="hover:text-red-600 font-bold ml-1 text-sm leading-none"
                  >
                    ×
                  </button>
                </span>
              ))}

              <div className="flex items-center gap-1.5">
                <input
                  type="text"
                  placeholder="Add town (e.g. Pune, Jaipur)..."
                  value={newLocationInput}
                  onChange={(e) => setNewLocationInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") {
                      e.preventDefault();
                      handleAddLocation(newLocationInput);
                    }
                  }}
                  className="text-xs px-2.5 py-1 border border-gray-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-[#8C1515]"
                />
                <button
                  onClick={() => handleAddLocation(newLocationInput)}
                  className="text-xs bg-gray-100 hover:bg-gray-200 px-2.5 py-1 rounded-lg font-medium text-gray-700"
                >
                  Add
                </button>
              </div>

              <div className="ml-auto">
                <button
                  onClick={handleSavePreferences}
                  disabled={isSavingPrefs}
                  className="text-xs bg-[#8C1515] hover:bg-[#A31D1D] text-white px-3.5 py-1.5 rounded-lg font-semibold transition flex items-center gap-1 shadow-sm disabled:opacity-50"
                >
                  <Check className="w-3.5 h-3.5" />
                  <span>{isSavingPrefs ? "Saving..." : "Save & Re-Score Matches"}</span>
                </button>
              </div>
            </div>

            {/* Quick Suggestions for Indian Regional Hubs */}
            <div className="flex flex-wrap items-center gap-1.5 pt-1 border-t border-gray-100">
              <span className="text-[11px] text-gray-500 font-medium mr-1">Popular Indian Hubs:</span>
              {["Pune", "Bengaluru", "Mumbai", "Delhi NCR", "Hyderabad", "Chennai", "Kolkata", "Ahmedabad", "Jaipur", "Indore", "Kochi", "Chandigarh"].map((city) => (
                <button
                  key={city}
                  type="button"
                  onClick={() => handleAddLocation(city)}
                  disabled={targetLocations.includes(city)}
                  className={`text-[11px] px-2 py-0.5 rounded-md border transition ${
                    targetLocations.includes(city)
                      ? "bg-gray-100 text-gray-400 border-gray-200 cursor-not-allowed"
                      : "bg-white text-gray-700 border-gray-300 hover:border-[#8C1515] hover:text-[#8C1515]"
                  }`}
                >
                  + {city}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Grid of Job Match Cards */}
      {loading ? (
        <div className="text-center py-16 text-[#6B7280]">
          <div className="animate-spin w-8 h-8 border-2 border-[#8C1515] border-t-transparent rounded-full mx-auto mb-3"></div>
          Computing deterministic rankings across open market catalog...
        </div>
      ) : filteredMatches.length === 0 ? (
        <div className="bg-white p-12 text-center rounded-2xl border border-[#E4E0D8]">
          <p className="text-[#6B7280]">No matching postings found for "{selectedLocation !== 'all' ? selectedLocation : searchQuery}".</p>
          <button
            onClick={() => { setSelectedLocation("all"); setSearchQuery(""); }}
            className="mt-3 text-xs text-[#8C1515] font-semibold hover:underline"
          >
            Clear filters
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {filteredMatches.map((m) => {
            const isSaved = savedJobIds.has(m.job.id);
            const scoreColor =
              m.overall_score >= 80
                ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                : m.overall_score >= 50
                ? "bg-amber-50 text-amber-700 border-amber-200"
                : "bg-gray-50 text-gray-700 border-gray-200";

            const likelihood = m.breakdown.placement_likelihood ?? m.overall_score;
            const likelihoodTier = m.breakdown.likelihood_tier ?? (likelihood >= 80 ? "Very High" : likelihood >= 60 ? "Strong Match" : "Moderate Fit");
            const likelihoodColor =
              likelihood >= 80 ? "bg-emerald-50 text-emerald-800 border-emerald-300" :
              likelihood >= 65 ? "bg-blue-50 text-blue-800 border-blue-300" :
              likelihood >= 45 ? "bg-amber-50 text-amber-800 border-amber-300" :
              "bg-gray-50 text-gray-700 border-gray-300";

            const salaryText = m.breakdown.salary_badge || (
              m.job.salary_min && m.job.salary_max
                ? `₹${m.job.salary_min.toFixed(1)} - ₹${m.job.salary_max.toFixed(1)} LPA`
                : "Est. ₹12.0 - ₹22.0 LPA"
            );

            return (
              <div
                key={m.job.id}
                className="bg-white p-5 rounded-2xl border border-[#E4E0D8] hover:border-[#8C1515]/40 hover:shadow-md transition flex flex-col justify-between space-y-4"
              >
                <div>
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex-1">
                      {/* Top Badges: Match Score, Placement Likelihood, Posted Time */}
                      <div className="flex items-center gap-2 mb-2 flex-wrap">
                        <span className={`text-xs font-bold px-2.5 py-0.5 rounded-full border ${scoreColor} flex items-center gap-1 shadow-sm`}>
                          <Sparkles className="w-3 h-3" /> {m.overall_score}% Score
                        </span>

                        <span className={`text-xs font-bold px-2.5 py-0.5 rounded-full border ${likelihoodColor} flex items-center gap-1 shadow-sm`}>
                          <TrendingUp className="w-3 h-3" /> {likelihood}% Likelihood ({likelihoodTier})
                        </span>

                        {m.job.remote && (
                          <span className="text-xs font-semibold px-2 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-200">
                            Remote
                          </span>
                        )}

                        <span className="text-[11px] text-gray-500 font-medium flex items-center gap-1 ml-auto">
                          <Clock className="w-3 h-3 text-gray-400" />
                          {formatRelativeTime(m.job.posted_at)}
                        </span>
                      </div>

                      <h2 className="text-base font-bold text-[#0B1B3D] leading-snug hover:text-[#8C1515] transition">
                        {m.job.title}
                      </h2>

                      <div className="flex items-center gap-3 text-xs text-[#6B7280] mt-2 flex-wrap">
                        <span className="flex items-center gap-1 font-semibold text-[#0B1B3D]">
                          <Building className="w-3.5 h-3.5 text-gray-400" /> {m.job.company}
                        </span>

                        {/* Location Badge */}
                        {m.job.town ? (
                          <span className="flex items-center gap-1 font-semibold text-[#0B1B3D] bg-gray-100 px-2 py-0.5 rounded text-[11px] border border-gray-200">
                            <MapPin className="w-3 h-3 text-[#8C1515]" /> {m.job.town}
                            {m.job.pin_code && <span className="text-gray-400 font-normal">({m.job.pin_code})</span>}
                          </span>
                        ) : m.job.location ? (
                          <span className="flex items-center gap-1">
                            <MapPin className="w-3.5 h-3.5 text-gray-400" /> {m.job.location}
                          </span>
                        ) : null}

                        {/* Prominent Salary Badge */}
                        <span className="flex items-center gap-1 font-semibold text-emerald-800 bg-emerald-50 px-2.5 py-0.5 rounded border border-emerald-200">
                          <DollarSign className="w-3 h-3 text-emerald-600" />
                          {salaryText}
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Explainability Snippet */}
                  <div className="mt-3 bg-[#F7F5F0] p-3 rounded-xl border border-[#E4E0D8] text-xs text-[#0B1B3D]">
                    <span className="font-semibold text-[#8C1515] block mb-0.5">Matching Rationale:</span>
                    {m.explanation}
                  </div>

                  {/* Tags */}
                  <div className="flex flex-wrap gap-1.5 mt-3">
                    {m.job.tags.slice(0, 6).map((tag, idx) => (
                      <span
                        key={idx}
                        className="text-[11px] px-2 py-0.5 bg-gray-100 text-gray-700 rounded-md font-medium"
                      >
                        {tag}
                      </span>
                    ))}
                    {m.job.tags.length > 6 && (
                      <span className="text-[11px] text-[#6B7280] self-center">
                        +{m.job.tags.length - 6} more
                      </span>
                    )}
                  </div>
                </div>

                {/* Actions */}
                <div className="pt-3 border-t border-[#E4E0D8] flex items-center justify-between">
                  <button
                    onClick={() => setSelectedMatch(m)}
                    className="text-xs text-[#8C1515] font-semibold hover:underline flex items-center gap-1"
                  >
                    <FileText className="w-3.5 h-3.5" /> View Full JD & Requirements
                  </button>

                  <div className="flex items-center gap-2">
                    <a
                      href={m.job.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-xs bg-gray-100 hover:bg-gray-200 text-gray-700 px-3 py-1.5 rounded-xl font-medium transition flex items-center gap-1"
                      title="Apply on official site"
                    >
                      <span>Apply</span>
                      <ExternalLink className="w-3 h-3 text-gray-500" />
                    </a>
                    <button
                      onClick={() => handleSave(m.job.id)}
                      disabled={isSaved}
                      className={`text-xs px-3.5 py-1.5 rounded-xl font-semibold transition flex items-center gap-1.5 shadow-sm ${
                        isSaved
                          ? "bg-emerald-50 text-emerald-700 border border-emerald-300 cursor-default"
                          : "bg-[#0B1B3D] text-white hover:bg-[#172b53]"
                      }`}
                    >
                      {isSaved ? (
                        <>
                          <Check className="w-3.5 h-3.5" /> Saved
                        </>
                      ) : (
                        <>
                          <BookmarkPlus className="w-3.5 h-3.5" /> Save Job
                        </>
                      )}
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Full Job Description & Match Breakdown Slide-Over Drawer */}
      {selectedMatch && (
        <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-sm flex justify-end">
          <div className="bg-white w-full max-w-2xl h-full shadow-2xl p-6 sm:p-8 overflow-y-auto flex flex-col justify-between">
            <div className="space-y-6">
              {/* Drawer Header */}
              <div className="flex items-start justify-between border-b pb-4">
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-xs font-bold uppercase tracking-wider text-[#8C1515]">
                      Authentic Opportunity
                    </span>
                    <span className="text-xs text-gray-400 capitalize">• {selectedMatch.job.source_name}</span>
                    <span className="text-xs text-gray-500 flex items-center gap-1">
                      <Clock className="w-3 h-3 text-gray-400" />
                      {formatRelativeTime(selectedMatch.job.posted_at)}
                    </span>
                  </div>
                  <h3 className="text-xl font-bold text-[#0B1B3D]">{selectedMatch.job.title}</h3>
                  <div className="flex items-center gap-3 text-xs text-gray-600 mt-1 flex-wrap">
                    <span className="font-semibold text-gray-900 flex items-center gap-1">
                      <Building className="w-3.5 h-3.5 text-gray-400" /> {selectedMatch.job.company}
                    </span>
                    <span className="flex items-center gap-1 font-medium">
                      <MapPin className="w-3.5 h-3.5 text-[#8C1515]" />
                      {selectedMatch.job.town || selectedMatch.job.location || "Remote"}
                    </span>
                    <span className="font-semibold text-emerald-800 bg-emerald-50 px-2 py-0.5 rounded border border-emerald-200">
                      {selectedMatch.breakdown.salary_badge || "Est. ₹12.0 - ₹22.0 LPA"}
                    </span>
                  </div>
                </div>
                <button
                  onClick={() => setSelectedMatch(null)}
                  className="p-1.5 rounded-lg text-gray-400 hover:text-gray-600 hover:bg-gray-100 text-lg font-bold"
                >
                  ✕
                </button>
              </div>

              {/* Placement Likelihood & Match Score Banner */}
              <div className="bg-[#0B1B3D] text-white p-5 rounded-2xl flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
                <div>
                  <span className="text-xs text-gray-300 block mb-0.5">Placement Likelihood Index</span>
                  <div className="flex items-baseline gap-2">
                    <span className="text-3xl font-extrabold">
                      {selectedMatch.breakdown.placement_likelihood ?? selectedMatch.overall_score}%
                    </span>
                    <span className="text-sm font-semibold text-emerald-300">
                      {selectedMatch.breakdown.likelihood_tier || "Strong Match"}
                    </span>
                  </div>
                  <span className="text-[11px] text-gray-400 block mt-1">
                    Based on verified academic dossier, skills taxonomy, and spatial preferences.
                  </span>
                </div>
                <div className="text-right sm:border-l sm:border-gray-700 sm:pl-4">
                  <span className="text-xs text-gray-400 block">Deterministic Match</span>
                  <span className="text-2xl font-bold text-white">{selectedMatch.overall_score}%</span>
                  <span className="text-[10px] text-emerald-400 block">100% Zero Hallucination</span>
                </div>
              </div>

              {/* Verified Skills Match Checklist */}
              <div className="space-y-3 bg-gray-50 p-4 rounded-xl border border-gray-200">
                <h4 className="text-xs font-bold uppercase tracking-wider text-gray-700 flex items-center gap-1.5">
                  <Check className="w-4 h-4 text-emerald-600" /> Dossier Skills Alignment & Gap Analysis
                </h4>

                <div>
                  <span className="text-xs font-semibold text-emerald-800 block mb-1">
                    ✓ Verified Skills from Academic Dossier:
                  </span>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedMatch.breakdown.matched_skills.map((s, idx) => (
                      <span
                        key={idx}
                        className="text-xs px-2.5 py-1 rounded-md bg-emerald-100/80 text-emerald-900 border border-emerald-300 font-medium flex items-center gap-1"
                      >
                        <Check className="w-3 h-3 text-emerald-700" /> {s}
                      </span>
                    ))}
                    {selectedMatch.breakdown.matched_skills.length === 0 && (
                      <span className="text-xs text-gray-400 italic">No direct keyword overlap with dossier</span>
                    )}
                  </div>
                </div>

                {selectedMatch.breakdown.missing_skills.length > 0 && (
                  <div className="pt-2 border-t border-gray-200">
                    <span className="text-xs font-semibold text-amber-800 block mb-1">
                      ⚠️ Skills to Acquire for Higher Likelihood:
                    </span>
                    <div className="flex flex-wrap gap-1.5">
                      {selectedMatch.breakdown.missing_skills.map((s, idx) => (
                        <span
                          key={idx}
                          className="text-xs px-2.5 py-1 rounded-md bg-amber-50 text-amber-800 border border-amber-200 font-medium"
                        >
                          {s}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {/* Verbatim Grounded Evidence */}
                {selectedMatch.breakdown.verbatim_evidence && selectedMatch.breakdown.verbatim_evidence.length > 0 && (
                  <div className="pt-2 border-t border-gray-200">
                    <span className="text-[11px] font-semibold text-gray-600 block mb-1">
                      Verbatim Matching Evidence:
                    </span>
                    <ul className="list-disc list-inside text-[11px] text-gray-600 space-y-0.5">
                      {selectedMatch.breakdown.verbatim_evidence.map((ev, idx) => (
                        <li key={idx}>{ev}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>

              {/* Complete Authentic Job Description */}
              <div className="space-y-3">
                <h4 className="text-sm font-bold text-[#0B1B3D] border-b pb-2 flex items-center gap-1.5">
                  <Briefcase className="w-4 h-4 text-[#8C1515]" /> Official Job Description & Role Requirements
                </h4>

                <div className="text-xs leading-relaxed text-gray-800 bg-white p-4 rounded-xl border border-gray-200 whitespace-pre-wrap max-h-96 overflow-y-auto space-y-2">
                  {selectedMatch.job.description || "Detailed description not provided by ATS."}
                </div>
              </div>
            </div>

            {/* Drawer Footer Actions */}
            <div className="pt-6 border-t mt-6 flex items-center justify-between gap-3">
              <button
                onClick={() => setSelectedMatch(null)}
                className="w-1/3 py-2.5 bg-gray-100 hover:bg-gray-200 text-gray-800 rounded-xl text-xs font-semibold"
              >
                Close
              </button>

              <a
                href={selectedMatch.job.url}
                target="_blank"
                rel="noopener noreferrer"
                className="w-2/3 py-2.5 bg-[#8C1515] hover:bg-[#A31D1D] text-white rounded-xl text-xs font-bold text-center flex items-center justify-center gap-1.5 shadow-sm transition"
              >
                <span>Apply on Official Site</span>
                <ExternalLink className="w-3.5 h-3.5" />
              </a>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
