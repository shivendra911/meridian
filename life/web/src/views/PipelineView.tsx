import React, { useState, useEffect } from "react";
import { PipelineOverview, SavedJob, PipelineEvent } from "../types";
import { api } from "../api/client";
import {
  Kanban,
  Building,
  MapPin,
  ExternalLink,
  ChevronRight,
  Clock,
  History,
  CheckCircle2,
  XCircle,
  FileText,
} from "lucide-react";

const STAGES = [
  { key: "saved", label: "Saved", color: "border-blue-300 bg-blue-50/50" },
  { key: "applied", label: "Applied", color: "border-purple-300 bg-purple-50/50" },
  { key: "interviewing", label: "Interviewing", color: "border-amber-300 bg-amber-50/50" },
  { key: "offered", label: "Offered", color: "border-emerald-300 bg-emerald-50/50" },
  { key: "rejected", label: "Archived / Rejected", color: "border-gray-300 bg-gray-50/50" },
];

export const PipelineView: React.FC = () => {
  const [pipeline, setPipeline] = useState<PipelineOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<"kanban" | "timeline">("kanban");
  const [updatingId, setUpdatingId] = useState<string | null>(null);

  const fetchPipeline = async () => {
    setLoading(true);
    try {
      const data = await api.getPipeline();
      setPipeline(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPipeline();
  }, []);

  const handleAdvance = async (savedJobId: string, nextStatus: string) => {
    setUpdatingId(savedJobId);
    try {
      await api.updateSavedJobStatus(savedJobId, nextStatus, `Advanced to ${nextStatus}`);
      await fetchPipeline();
    } catch (err) {
      console.error(err);
    } finally {
      setUpdatingId(null);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white p-6 rounded-2xl border border-[#E4E0D8] shadow-sm flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <span className="text-xs font-semibold px-2 py-0.5 rounded bg-[#EEF1F8] text-[#0B1B3D]">
            Personal Pipeline Ledger
          </span>
          <h1 className="text-2xl font-bold text-[#0B1B3D] mt-1">Application Pipeline & Career Arc</h1>
          <p className="text-sm text-[#6B7280] mt-1">
            Track your open-market job applications through interview stages and offer negotiations.
          </p>
        </div>

        {/* View Toggle */}
        <div className="flex bg-[#F7F5F0] p-1 rounded-xl border border-[#E4E0D8]">
          <button
            onClick={() => setActiveTab("kanban")}
            className={`px-3 py-1.5 text-xs font-semibold rounded-lg transition cursor-pointer flex items-center gap-1.5 ${
              activeTab === "kanban" ? "bg-white text-[#0B1B3D] shadow-xs" : "text-[#6B7280] hover:text-[#0B1B3D]"
            }`}
          >
            <Kanban className="w-3.5 h-3.5" /> Stage Kanban
          </button>
          <button
            onClick={() => setActiveTab("timeline")}
            className={`px-3 py-1.5 text-xs font-semibold rounded-lg transition cursor-pointer flex items-center gap-1.5 ${
              activeTab === "timeline" ? "bg-white text-[#0B1B3D] shadow-xs" : "text-[#6B7280] hover:text-[#0B1B3D]"
            }`}
          >
            <History className="w-3.5 h-3.5" /> Timeline History
          </button>
        </div>
      </div>

      {loading ? (
        <div className="text-center py-16 text-[#6B7280]">
          <div className="animate-spin w-8 h-8 border-2 border-[#8C1515] border-t-transparent rounded-full mx-auto mb-3"></div>
          Loading your career pipeline...
        </div>
      ) : activeTab === "kanban" ? (
        /* Kanban Board */
        <div className="grid grid-cols-1 md:grid-cols-5 gap-4 items-start">
          {STAGES.map((stage) => {
            const jobs = pipeline?.stages[stage.key] || [];
            return (
              <div key={stage.key} className="bg-white rounded-2xl border border-[#E4E0D8] p-4 space-y-3 min-h-[480px]">
                <div className="flex items-center justify-between border-b border-[#E4E0D8] pb-2">
                  <span className="text-xs font-bold text-[#0B1B3D] uppercase tracking-wider">
                    {stage.label}
                  </span>
                  <span className="text-xs font-bold px-2 py-0.5 rounded-full bg-[#F7F5F0] text-[#0B1B3D] border border-[#E4E0D8]">
                    {jobs.length}
                  </span>
                </div>

                <div className="space-y-3">
                  {jobs.map((job: any) => (
                    <div
                      key={job.id}
                      className="p-3.5 bg-[#F7F5F0] hover:bg-white rounded-xl border border-[#E4E0D8] hover:shadow-xs transition space-y-2.5"
                    >
                      <div>
                        <h4 className="text-xs font-bold text-[#0B1B3D] leading-snug line-clamp-2">
                          {job.title}
                        </h4>
                        <span className="text-[11px] text-[#6B7280] flex items-center gap-1 mt-0.5">
                          <Building className="w-3 h-3" /> {job.company}
                        </span>
                      </div>

                      {job.notes && (
                        <p className="text-[11px] text-gray-600 bg-white/80 p-2 rounded-lg border border-[#E4E0D8] italic">
                          "{job.notes}"
                        </p>
                      )}

                      {/* Advance Stage Controls */}
                      <div className="pt-2 border-t border-[#E4E0D8] flex items-center justify-between">
                        {job.url && (
                          <a
                            href={job.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-gray-400 hover:text-[#0B1B3D]"
                          >
                            <ExternalLink className="w-3.5 h-3.5" />
                          </a>
                        )}

                        <div className="flex gap-1 ml-auto">
                          {stage.key === "saved" && (
                            <button
                              onClick={() => handleAdvance(job.id, "applied")}
                              disabled={updatingId === job.id}
                              className="text-[11px] px-2 py-1 bg-[#0B1B3D] text-white rounded font-medium hover:bg-[#16295A] cursor-pointer"
                            >
                              Apply →
                            </button>
                          )}
                          {stage.key === "applied" && (
                            <button
                              onClick={() => handleAdvance(job.id, "interviewing")}
                              disabled={updatingId === job.id}
                              className="text-[11px] px-2 py-1 bg-amber-600 text-white rounded font-medium hover:bg-amber-700 cursor-pointer"
                            >
                              Interview →
                            </button>
                          )}
                          {stage.key === "interviewing" && (
                            <button
                              onClick={() => handleAdvance(job.id, "offered")}
                              disabled={updatingId === job.id}
                              className="text-[11px] px-2 py-1 bg-emerald-700 text-white rounded font-medium hover:bg-emerald-800 cursor-pointer"
                            >
                              Offer 🎉
                            </button>
                          )}
                          {stage.key !== "rejected" && (
                            <button
                              onClick={() => handleAdvance(job.id, "rejected")}
                              disabled={updatingId === job.id}
                              className="text-[11px] px-1.5 py-1 text-gray-400 hover:text-red-600 rounded cursor-pointer"
                              title="Archive or mark rejected"
                            >
                              ✕
                            </button>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}

                  {jobs.length === 0 && (
                    <div className="text-center py-10 text-[11px] text-gray-400">
                      No applications in {stage.label.toLowerCase()}
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      ) : (
        /* Timeline View */
        <div className="bg-white p-6 rounded-2xl border border-[#E4E0D8] shadow-sm space-y-4">
          <h3 className="text-base font-bold text-[#0B1B3D] mb-4">Historical Pipeline Activity Log</h3>
          {pipeline?.timeline.map((ev, i) => (
            <div key={i} className="flex gap-4 items-start border-l-2 border-[#0B1B3D]/20 pl-4 py-2 relative">
              <div className="w-2.5 h-2.5 rounded-full bg-[#8C1515] absolute -left-[6px] top-3.5"></div>
              <div className="flex-1 bg-[#F7F5F0] p-3 rounded-xl border border-[#E4E0D8]">
                <div className="flex items-center justify-between text-xs text-[#6B7280]">
                  <span className="font-semibold text-[#0B1B3D]">{ev.job_title} at {ev.company}</span>
                  <span className="flex items-center gap-1 font-mono">
                    <Clock className="w-3 h-3" /> {new Date(ev.timestamp).toLocaleString()}
                  </span>
                </div>
                <div className="text-xs text-[#0B1B3D] mt-1">
                  Transitioned: <span className="capitalize font-semibold text-gray-500">{ev.from_status}</span> →{" "}
                  <span className="capitalize font-semibold text-[#8C1515]">{ev.to_status}</span>
                </div>
                {ev.note && <p className="text-xs text-gray-600 mt-1 italic">"{ev.note}"</p>}
              </div>
            </div>
          ))}

          {pipeline?.timeline.length === 0 && (
            <p className="text-sm text-gray-400 text-center py-8">No pipeline events recorded yet.</p>
          )}
        </div>
      )}
    </div>
  );
};
