import React, { useState } from "react";
import { api } from "../api/client";
import {
  ShieldCheck,
  Download,
  Trash2,
  Lock,
  FileCheck,
  AlertTriangle,
} from "lucide-react";

interface Props {
  onAccountDeleted: () => void;
}

export const PrivacySettingsView: React.FC<Props> = ({ onAccountDeleted }) => {
  const [matchingConsent, setMatchingConsent] = useState(true);
  const [analyticsConsent, setAnalyticsConsent] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [showConfirmDelete, setShowConfirmDelete] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  const handleToggleConsent = async (purpose: string, currentVal: boolean, setter: (v: boolean) => void) => {
    const newVal = !currentVal;
    setter(newVal);
    try {
      await api.recordConsent(purpose, newVal ? "granted" : "withdrawn");
      setMsg(`Consent for '${purpose}' recorded as ${newVal ? "GRANTED" : "WITHDRAWN"}.`);
      setTimeout(() => setMsg(null), 3000);
    } catch (err: any) {
      setMsg(`Failed to record consent: ${err.message}`);
    }
  };

  const handleExport = async () => {
    setExporting(true);
    try {
      const data = await api.exportData();
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `meridian-life-dossier-export-${new Date().toISOString().split("T")[0]}.json`;
      a.click();
      URL.revokeObjectURL(url);
      setMsg("Data portability bundle generated and downloaded successfully.");
      setTimeout(() => setMsg(null), 4000);
    } catch (err: any) {
      setMsg(`Export failed: ${err.message}`);
    } finally {
      setExporting(false);
    }
  };

  const handleDelete = async () => {
    setDeleting(true);
    try {
      await api.deleteAccount();
      onAccountDeleted();
    } catch (err: any) {
      setMsg(`Account erasure failed: ${err.message}`);
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      {/* Header */}
      <div className="bg-white p-6 rounded-2xl border border-[#E4E0D8] shadow-sm flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-semibold px-2 py-0.5 rounded bg-emerald-50 text-emerald-800 border border-emerald-200 flex items-center gap-1">
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-700" /> DPDP Act 2023 Compliant
            </span>
          </div>
          <h1 className="text-2xl font-bold text-[#0B1B3D]">Privacy, Consent & Data Governance</h1>
          <p className="text-sm text-[#6B7280] mt-1">
            Manage your purpose-limited data processing consent, exercise data portability, or initiate complete account erasure.
          </p>
        </div>
      </div>

      {msg && (
        <div className="p-4 rounded-xl bg-blue-50 border border-blue-200 text-blue-900 text-sm">
          {msg}
        </div>
      )}

      {/* Purpose Consent Ledger */}
      <div className="bg-white p-6 rounded-2xl border border-[#E4E0D8] shadow-sm space-y-4">
        <h2 className="text-base font-bold text-[#0B1B3D] flex items-center gap-2 border-b border-[#E4E0D8] pb-3">
          <FileCheck className="w-4 h-4 text-[#8C1515]" /> Purpose-Limited Consent Management
        </h2>

        <div className="space-y-4">
          <div className="flex items-center justify-between p-3.5 bg-[#F7F5F0] rounded-xl border border-[#E4E0D8]">
            <div>
              <h3 className="text-sm font-bold text-[#0B1B3D]">Open-Market Job Matching</h3>
              <p className="text-xs text-[#6B7280] mt-0.5">
                Allows computing deterministic relevance scores between your university dossier and public job listings.
              </p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input
                type="checkbox"
                checked={matchingConsent}
                onChange={() => handleToggleConsent("market_job_matching", matchingConsent, setMatchingConsent)}
                className="sr-only peer"
              />
              <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-[#8C1515]"></div>
            </label>
          </div>

          <div className="flex items-center justify-between p-3.5 bg-[#F7F5F0] rounded-xl border border-[#E4E0D8]">
            <div>
              <h3 className="text-sm font-bold text-[#0B1B3D]">Skills-Gap Analytics</h3>
              <p className="text-xs text-[#6B7280] mt-0.5">
                Enables statistical aggregation of missing technical tags across open positions to recommend career focus areas.
              </p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input
                type="checkbox"
                checked={analyticsConsent}
                onChange={() => handleToggleConsent("skills_gap_analysis", analyticsConsent, setAnalyticsConsent)}
                className="sr-only peer"
              />
              <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-[#8C1515]"></div>
            </label>
          </div>
        </div>
      </div>

      {/* Data Portability (Export) */}
      <div className="bg-white p-6 rounded-2xl border border-[#E4E0D8] shadow-sm space-y-4">
        <h2 className="text-base font-bold text-[#0B1B3D] flex items-center gap-2 border-b border-[#E4E0D8] pb-3">
          <Download className="w-4 h-4 text-[#0B1B3D]" /> Right to Data Portability
        </h2>
        <p className="text-xs text-[#6B7280]">
          Download a complete, machine-readable JSON archive containing your identity links, verified academic snapshots, preferences, application pipeline history, and immutable consent records.
        </p>
        <button
          onClick={handleExport}
          disabled={exporting}
          className="px-4 py-2.5 bg-[#0B1B3D] hover:bg-[#16295A] text-white text-xs font-semibold rounded-xl flex items-center gap-2 transition cursor-pointer"
        >
          <Download className="w-4 h-4" />
          {exporting ? "Generating Export Package..." : "Export Full Career Dossier (JSON)"}
        </button>
      </div>

      {/* Danger Zone: Right to Erasure */}
      <div className="bg-red-50/50 p-6 rounded-2xl border border-red-200 shadow-sm space-y-4">
        <h2 className="text-base font-bold text-red-900 flex items-center gap-2 border-b border-red-200 pb-3">
          <Trash2 className="w-4 h-4 text-red-700" /> Right to Erasure (Account Deletion)
        </h2>
        <p className="text-xs text-red-800">
          Permanently and irreversibly delete your Meridian Life account. This action cascades across all snapshots, saved jobs, pipeline history, and preferences in accordance with DPDP Act standards.
        </p>

        {!showConfirmDelete ? (
          <button
            onClick={() => setShowConfirmDelete(true)}
            className="px-4 py-2.5 bg-red-700 hover:bg-red-800 text-white text-xs font-semibold rounded-xl transition cursor-pointer"
          >
            Initiate Account Erasure
          </button>
        ) : (
          <div className="p-4 bg-white rounded-xl border border-red-300 space-y-3">
            <div className="flex items-center gap-2 text-red-700 font-bold text-xs">
              <AlertTriangle className="w-4 h-4" /> Are you completely sure? This action cannot be undone.
            </div>
            <div className="flex gap-2">
              <button
                onClick={handleDelete}
                disabled={deleting}
                className="px-4 py-2 bg-red-700 hover:bg-red-800 text-white text-xs font-semibold rounded-lg transition"
              >
                {deleting ? "Erasing Records..." : "Yes, Permanently Delete My Data"}
              </button>
              <button
                onClick={() => setShowConfirmDelete(false)}
                className="px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 text-xs font-semibold rounded-lg transition"
              >
                Cancel
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
