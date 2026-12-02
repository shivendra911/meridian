import React, { useState } from "react";
import { UserProfile } from "../types";
import { api } from "../api/client";
import {
  GraduationCap,
  Award,
  BookOpen,
  RefreshCw,
  Link as LinkIcon,
  CheckCircle,
  Clock,
  ShieldCheck,
} from "lucide-react";

interface Props {
  profile: UserProfile | null;
  onRefresh: () => void;
}

export const DossierView: React.FC<Props> = ({ profile, onRefresh }) => {
  const [tokenInput, setTokenInput] = useState("");
  const [isLinking, setIsLinking] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  const handleLink = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!tokenInput.trim()) return;
    setIsLinking(true);
    setMsg(null);
    try {
      await api.linkPlaceflow(tokenInput.trim());
      setMsg("Placeflow university identity linked successfully!");
      setTokenInput("");
      onRefresh();
    } catch (err: any) {
      setMsg(`Link failed: ${err.message}`);
    } finally {
      setIsLinking(false);
    }
  };

  const snapshot = profile?.latest_snapshot;

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-[#0B1B3D] text-white p-6 rounded-2xl shadow-sm flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-semibold uppercase tracking-wider text-[#F5A524] bg-[#F5A524]/10 px-2 py-0.5 rounded">
              Institutional Truth
            </span>
            <span className="text-xs text-gray-300 flex items-center gap-1">
              <ShieldCheck className="w-3.5 h-3.5 text-green-400" /> Read-Only Verified
            </span>
          </div>
          <h1 className="text-2xl font-bold tracking-tight">Verified University Dossier</h1>
          <p className="text-sm text-gray-300 mt-1 max-w-xl">
            Your university credentials and placement dossier from Placeflow, preserved for life beyond graduation.
          </p>
        </div>
        <button
          onClick={onRefresh}
          className="flex items-center gap-2 px-4 py-2 bg-white/10 hover:bg-white/20 text-white rounded-lg text-sm font-medium transition cursor-pointer"
        >
          <RefreshCw className="w-4 h-4" /> Refresh Snapshot
        </button>
      </div>

      {msg && (
        <div className="p-4 rounded-xl bg-blue-50 border border-blue-200 text-blue-900 text-sm">
          {msg}
        </div>
      )}

      {/* Snapshot Cards */}
      {snapshot ? (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Main Info Card */}
          <div className="md:col-span-2 bg-white p-6 rounded-2xl border border-[#E4E0D8] shadow-sm space-y-6">
            <div className="flex items-start justify-between border-b border-[#E4E0D8] pb-4">
              <div>
                <h2 className="text-xl font-bold text-[#0B1B3D]">Candidate Credentials</h2>
                <p className="text-sm text-[#6B7280]">
                  Roll: <span className="font-mono text-[#0B1B3D] font-medium">{snapshot.placeflow_student_id}</span>
                </p>
              </div>
              <span className="inline-flex items-center gap-1 text-xs font-semibold px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">
                <CheckCircle className="w-3.5 h-3.5" /> Synchronized
              </span>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
              <div className="bg-[#F7F5F0] p-4 rounded-xl border border-[#E4E0D8]">
                <span className="text-xs text-[#6B7280] font-medium block">Cumulative GPA</span>
                <span className="text-2xl font-bold text-[#0B1B3D] mt-1 block">
                  {snapshot.cgpa ? snapshot.cgpa.toFixed(2) : "N/A"}
                </span>
                <span className="text-xs text-[#6B7280]">Out of 10.0 scale</span>
              </div>
              <div className="bg-[#F7F5F0] p-4 rounded-xl border border-[#E4E0D8]">
                <span className="text-xs text-[#6B7280] font-medium block">Department</span>
                <span className="text-sm font-bold text-[#0B1B3D] mt-1 block truncate">
                  {snapshot.department || "Engineering"}
                </span>
                <span className="text-xs text-[#6B7280]">Accredited</span>
              </div>
              <div className="bg-[#F7F5F0] p-4 rounded-xl border border-[#E4E0D8]">
                <span className="text-xs text-[#6B7280] font-medium block">Graduation Batch</span>
                <span className="text-2xl font-bold text-[#0B1B3D] mt-1 block">
                  {snapshot.graduation_year || "2025"}
                </span>
                <span className="text-xs text-[#6B7280]">Alumni Class</span>
              </div>
            </div>

            {/* Verified Skills */}
            <div>
              <h3 className="text-sm font-semibold text-[#0B1B3D] uppercase tracking-wider mb-3 flex items-center gap-2">
                <Award className="w-4 h-4 text-[#8C1515]" /> Verified University Skills ({snapshot.skills.length})
              </h3>
              <div className="flex flex-wrap gap-2">
                {snapshot.skills.map((skill, i) => (
                  <span
                    key={i}
                    className="px-3 py-1 bg-[#EEF1F8] text-[#0B1B3D] text-xs font-semibold rounded-lg border border-[#0B1B3D]/10"
                  >
                    {skill}
                  </span>
                ))}
              </div>
            </div>

            <div className="text-xs text-[#6B7280] flex items-center gap-1 pt-2 border-t border-[#E4E0D8]">
              <Clock className="w-3.5 h-3.5" /> Snapshot timestamp: {new Date(snapshot.snapshot_at).toLocaleString()}
            </div>
          </div>

          {/* Sync Placeflow Identity Card */}
          <div className="bg-white p-6 rounded-2xl border border-[#E4E0D8] shadow-sm flex flex-col justify-between">
            <div>
              <h3 className="text-base font-bold text-[#0B1B3D] mb-1 flex items-center gap-2">
                <LinkIcon className="w-4 h-4 text-[#8C1515]" /> Campus Token Sync
              </h3>
              <p className="text-xs text-[#6B7280] mb-4">
                Update or refresh your career dossier using your university session token.
              </p>
              <form onSubmit={handleLink} className="space-y-3">
                <input
                  type="text"
                  placeholder="Paste student session token..."
                  value={tokenInput}
                  onChange={(e) => setTokenInput(e.target.value)}
                  className="w-full text-xs p-2.5 border border-[#E4E0D8] rounded-lg focus:outline-none focus:ring-1 focus:ring-[#8C1515]"
                />
                <button
                  type="submit"
                  disabled={isLinking}
                  className="w-full py-2 bg-[#8C1515] hover:bg-[#701010] text-white text-xs font-semibold rounded-lg transition disabled:opacity-50 cursor-pointer"
                >
                  {isLinking ? "Validating with Campus..." : "Update Snapshot"}
                </button>
              </form>
            </div>
            <div className="mt-6 p-3 bg-[#F7F5F0] rounded-xl text-xs text-[#6B7280] border border-[#E4E0D8]">
              <strong>Anti-Corruption Guarantee:</strong> Placeflow data is ingested read-only via student Bearer authentication.
            </div>
          </div>
        </div>
      ) : (
        /* Empty State: Link Identity */
        <div className="bg-white p-8 rounded-2xl border border-[#E4E0D8] shadow-sm text-center max-w-lg mx-auto space-y-4">
          <div className="w-12 h-12 bg-[#8C1515]/10 text-[#8C1515] rounded-full flex items-center justify-center mx-auto">
            <GraduationCap className="w-6 h-6" />
          </div>
          <h2 className="text-xl font-bold text-[#0B1B3D]">Link Your University Placement Dossier</h2>
          <p className="text-sm text-[#6B7280]">
            Connect your Meridian Placeflow account to import your verified coursework, academic GPA, and placement skills into your permanent career arc.
          </p>
          <form onSubmit={handleLink} className="space-y-3 pt-2">
            <input
              type="text"
              placeholder="Enter your student session token (pf_session)..."
              value={tokenInput}
              onChange={(e) => setTokenInput(e.target.value)}
              className="w-full text-sm p-3 border border-[#E4E0D8] rounded-xl focus:outline-none focus:ring-2 focus:ring-[#8C1515]"
            />
            <button
              type="submit"
              disabled={isLinking}
              className="w-full py-2.5 bg-[#8C1515] hover:bg-[#701010] text-white font-medium text-sm rounded-xl transition cursor-pointer"
            >
              {isLinking ? "Linking Identity..." : "Link Placeflow Account"}
            </button>
          </form>
        </div>
      )}
    </div>
  );
};
