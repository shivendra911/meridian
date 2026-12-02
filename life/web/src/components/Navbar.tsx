import React from "react";
import { UserProfile } from "../types";
import {
  Compass,
  GraduationCap,
  Sparkles,
  Kanban,
  Target,
  Shield,
  LogOut,
  User,
  ExternalLink,
  Sliders,
} from "lucide-react";

export type NavTab = "dossier" | "market" | "pipeline" | "skills" | "privacy" | "admin";

interface Props {
  activeTab: NavTab;
  onTabChange: (tab: NavTab) => void;
  profile: UserProfile | null;
  onLogout: () => void;
}

export const Navbar: React.FC<Props> = ({
  activeTab,
  onTabChange,
  profile,
  onLogout,
}) => {
  const tabs = [
    { id: "dossier", label: "Academic Dossier", icon: GraduationCap },
    { id: "market", label: "Market Match", icon: Sparkles },
    { id: "pipeline", label: "Career Pipeline", icon: Kanban },
    { id: "skills", label: "Skills Gap", icon: Target },
    { id: "privacy", label: "Privacy & Consent", icon: Shield },
    { id: "admin", label: "Admin & Hub", icon: Sliders },
  ] as const;

  return (
    <header className="sticky top-0 z-50 bg-[#0B1B3D] text-white border-b border-gray-800 shadow-md">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Logo & Product Name */}
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-[#8C1515] to-[#B83A3A] flex items-center justify-center text-white shadow-sm ring-1 ring-white/20">
              <Compass className="w-6 h-6 animate-pulse" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-bold text-lg tracking-tight text-white">MERIDIAN</span>
                <span className="bg-[#8C1515] text-[10px] font-bold uppercase tracking-widest text-white px-2 py-0.5 rounded-full">
                  Life Layer
                </span>
              </div>
              <p className="text-[11px] text-gray-300 font-medium hidden sm:block">
                Beyond Campus Career Platform
              </p>
            </div>
          </div>

          {/* Navigation Tabs */}
          <nav className="hidden md:flex items-center space-x-1">
            {tabs.map((tab) => {
              const Icon = tab.icon;
              const isActive = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  onClick={() => onTabChange(tab.id as NavTab)}
                  className={`flex items-center gap-2 px-3.5 py-2 rounded-lg text-sm font-medium transition-all ${
                    isActive
                      ? "bg-[#8C1515] text-white shadow-sm font-semibold"
                      : "text-gray-300 hover:text-white hover:bg-white/10"
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  <span>{tab.label}</span>
                </button>
              );
            })}
          </nav>

          {/* User Profile / Status */}
          <div className="flex items-center gap-3">
            {profile ? (
              <div className="flex items-center gap-3">
                <div className="hidden lg:flex flex-col text-right">
                  <span className="text-xs font-semibold text-gray-200">
                    {profile.email}
                  </span>
                  <span className="text-[10px] text-emerald-400 flex items-center justify-end gap-1">
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-ping" />
                    Life Connected
                  </span>
                </div>
                <div className="w-8 h-8 rounded-full bg-gradient-to-br from-gray-700 to-gray-800 border border-gray-600 flex items-center justify-center text-xs font-bold text-gray-200">
                  <User className="w-4 h-4" />
                </div>
                <button
                  onClick={onLogout}
                  title="Sign Out"
                  className="p-1.5 text-gray-400 hover:text-red-400 hover:bg-white/10 rounded-lg transition-colors"
                >
                  <LogOut className="w-4 h-4" />
                </button>
              </div>
            ) : (
              <span className="text-xs text-gray-400">Not signed in</span>
            )}
          </div>
        </div>

        {/* Mobile Navigation Bar */}
        <div className="md:hidden flex overflow-x-auto py-2 space-x-1 border-t border-gray-800 scrollbar-none">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => onTabChange(tab.id as NavTab)}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap ${
                  isActive
                    ? "bg-[#8C1515] text-white font-semibold"
                    : "text-gray-300 hover:text-white"
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </div>
      </div>
    </header>
  );
};
