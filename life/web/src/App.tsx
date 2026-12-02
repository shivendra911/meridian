import React, { useState, useEffect } from "react";
import { Navbar, NavTab } from "./components/Navbar";
import { DossierView } from "./views/DossierView";
import { MatchingJobsView } from "./views/MatchingJobsView";
import { PipelineView } from "./views/PipelineView";
import { SkillsGapView } from "./views/SkillsGapView";
import { PrivacySettingsView } from "./views/PrivacySettingsView";
import { AdminDashboardView } from "./views/AdminDashboardView";
import { UserProfile } from "./types";
import { api } from "./api/client";
import {
  Compass,
  Lock,
  Mail,
  ArrowRight,
  ShieldAlert,
  Sparkles,
  Info,
  CheckCircle,
} from "lucide-react";

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<NavTab>("dossier");
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [authError, setAuthError] = useState<string | null>(null);
  const [authSubmitting, setAuthSubmitting] = useState(false);

  const fetchProfile = async () => {
    try {
      const data = await api.getMe();
      setProfile(data);
    } catch (err) {
      console.error("Failed to load user profile:", err);
      api.logout();
      setProfile(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (api.getToken()) {
      fetchProfile();
    } else {
      setLoading(false);
    }
  }, []);

  const handleAuthSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthError(null);
    setAuthSubmitting(true);
    try {
      if (authMode === "login") {
        await api.login(email, password);
      } else {
        await api.register(email, password);
      }
      await fetchProfile();
    } catch (err: any) {
      setAuthError(err.message || "Authentication failed. Check credentials.");
    } finally {
      setAuthSubmitting(false);
    }
  };

  const handleQuickDemo = async () => {
    setEmail("demo.student@meridian.life");
    setPassword("password123");
    setAuthError(null);
    setAuthSubmitting(true);
    try {
      try {
        await api.login("demo.student@meridian.life", "password123");
      } catch {
        await api.register("demo.student@meridian.life", "password123");
      }
      await fetchProfile();
    } catch (err: any) {
      setAuthError(`Demo login error: ${err.message}`);
    } finally {
      setAuthSubmitting(false);
    }
  };

  const handleLogout = () => {
    api.logout();
    setProfile(null);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="w-12 h-12 rounded-2xl bg-[#0B1B3D] flex items-center justify-center text-white shadow-lg animate-bounce">
            <Compass className="w-7 h-7 text-[#F5A524]" />
          </div>
          <p className="text-sm font-semibold text-gray-600">Connecting to Meridian Life Layer...</p>
        </div>
      </div>
    );
  }

  // Unauthenticated screen
  if (!profile) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-900 via-[#0B1B3D] to-slate-950 flex flex-col justify-between text-white">
        {/* Header */}
        <header className="px-6 py-6 max-w-7xl mx-auto w-full flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-[#8C1515] to-[#B83A3A] flex items-center justify-center shadow-md">
              <Compass className="w-6 h-6 text-white" />
            </div>
            <div>
              <span className="font-bold text-lg tracking-tight text-white">MERIDIAN</span>
              <span className="ml-2 text-xs uppercase tracking-wider text-[#F5A524] bg-[#F5A524]/10 px-2 py-0.5 rounded-full border border-[#F5A524]/20">
                Life Layer
              </span>
            </div>
          </div>
          <div className="flex items-center gap-4 text-xs text-gray-400">
            <span className="flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
              Placeflow Safe (Read-Only)
            </span>
          </div>
        </header>

        {/* Main Content */}
        <main className="max-w-4xl mx-auto w-full px-4 py-8 flex flex-col md:flex-row items-center gap-12">
          {/* Pitch */}
          <div className="flex-1 space-y-6">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 text-xs font-medium text-gray-300 border border-white/10">
              <Sparkles className="w-3.5 h-3.5 text-[#F5A524]" />
              <span>Campus to Career Continuum</span>
            </div>
            <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight text-white leading-tight">
              Your career arc in the <span className="text-transparent bg-clip-text bg-gradient-to-r from-red-400 to-[#F5A524]">open job market</span>.
            </h1>
            <p className="text-base text-gray-300 leading-relaxed">
              Placeflow anchors your university placement process. Meridian Life Layer is your personal, sovereign career portal that stays with you after graduation: deterministic matching, open-market ingestion, and DPDP-compliant data control.
            </p>
            <div className="grid grid-cols-2 gap-4 pt-2">
              <div className="bg-white/5 border border-white/10 rounded-xl p-4">
                <h4 className="text-sm font-semibold text-white mb-1">0% Hallucination</h4>
                <p className="text-xs text-gray-400">Deterministic scoring with transparent, auditable point breakdowns.</p>
              </div>
              <div className="bg-white/5 border border-white/10 rounded-xl p-4">
                <h4 className="text-sm font-semibold text-white mb-1">DPDP 2023 Ready</h4>
                <p className="text-xs text-gray-400">Consent toggles, sovereign export bundles, and one-click right to erase.</p>
              </div>
            </div>
          </div>

          {/* Auth Card */}
          <div className="w-full md:w-96 bg-white/10 backdrop-blur-md border border-white/15 rounded-2xl p-6 shadow-2xl">
            <div className="flex border-b border-white/10 mb-6">
              <button
                onClick={() => setAuthMode("login")}
                className={`flex-1 pb-3 text-sm font-semibold transition-colors ${
                  authMode === "login"
                    ? "text-white border-b-2 border-[#8C1515]"
                    : "text-gray-400 hover:text-gray-200"
                }`}
              >
                Sign In
              </button>
              <button
                onClick={() => setAuthMode("register")}
                className={`flex-1 pb-3 text-sm font-semibold transition-colors ${
                  authMode === "register"
                    ? "text-white border-b-2 border-[#8C1515]"
                    : "text-gray-400 hover:text-gray-200"
                }`}
              >
                Create Account
              </button>
            </div>

            {authError && (
              <div className="mb-4 p-3 bg-red-500/20 border border-red-500/40 rounded-xl text-xs text-red-200 flex items-start gap-2">
                <ShieldAlert className="w-4 h-4 shrink-0 text-red-400 mt-0.5" />
                <span>{authError}</span>
              </div>
            )}

            <form onSubmit={handleAuthSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-gray-300 mb-1">Email Address</label>
                <div className="relative">
                  <Mail className="w-4 h-4 text-gray-400 absolute left-3 top-3" />
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="student@example.com"
                    className="w-full bg-white/5 border border-white/10 rounded-xl pl-9 pr-3 py-2 text-sm text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-[#8C1515]"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-gray-300 mb-1">Password</label>
                <div className="relative">
                  <Lock className="w-4 h-4 text-gray-400 absolute left-3 top-3" />
                  <input
                    type="password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••"
                    className="w-full bg-white/5 border border-white/10 rounded-xl pl-9 pr-3 py-2 text-sm text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-[#8C1515]"
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={authSubmitting}
                className="w-full bg-[#8C1515] hover:bg-[#A31D1D] text-white py-2.5 rounded-xl font-semibold text-sm transition-all flex items-center justify-center gap-2 shadow-lg disabled:opacity-50"
              >
                <span>{authSubmitting ? "Processing..." : authMode === "login" ? "Sign In to Life" : "Register Account"}</span>
                <ArrowRight className="w-4 h-4" />
              </button>
            </form>

            <div className="mt-5 pt-4 border-t border-white/10">
              <button
                onClick={handleQuickDemo}
                disabled={authSubmitting}
                className="w-full bg-white/10 hover:bg-white/20 text-gray-200 hover:text-white py-2 rounded-xl text-xs font-medium transition-colors flex items-center justify-center gap-1.5"
              >
                <Sparkles className="w-3.5 h-3.5 text-[#F5A524]" />
                <span>Explore Instant Quick Demo (One-Click)</span>
              </button>
            </div>
          </div>
        </main>

        {/* Footer */}
        <footer className="px-6 py-4 border-t border-white/10 text-center text-xs text-gray-500">
          <p>
            Meridian Life Layer • Operating in compliance with Digital Personal Data Protection Act 2023.
          </p>
        </footer>
      </div>
    );
  }

  // Authenticated screen
  return (
    <div className="min-h-screen bg-gray-50 flex flex-col text-gray-900">
      <Navbar
        activeTab={activeTab}
        onTabChange={setActiveTab}
        profile={profile}
        onLogout={handleLogout}
      />

      <main className="flex-1 max-w-7xl mx-auto w-full px-4 sm:px-6 lg:px-8 py-8">
        {activeTab === "dossier" && (
          <DossierView profile={profile} onRefresh={fetchProfile} />
        )}
        {activeTab === "market" && <MatchingJobsView />}
        {activeTab === "pipeline" && <PipelineView />}
        {activeTab === "skills" && <SkillsGapView profile={profile} />}
        {activeTab === "privacy" && (
          <PrivacySettingsView onAccountDeleted={handleLogout} />
        )}
        {activeTab === "admin" && <AdminDashboardView />}
      </main>

      <footer className="bg-white border-t border-gray-200 py-6">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between text-xs text-gray-500 gap-3">
          <div className="flex items-center gap-2">
            <span className="font-semibold text-gray-700">Meridian Life Layer v1.0</span>
            <span>•</span>
            <span>Separate sovereign boundary</span>
            <span>•</span>
            <span className="text-emerald-600 font-medium">Placeflow Safe</span>
          </div>
          <div className="flex items-center gap-4">
            <span>Market Service (Port 8010)</span>
            <span>Life API (Port 8020)</span>
            <span>Life Web (Port 5174)</span>
          </div>
        </div>
      </footer>
    </div>
  );
};
