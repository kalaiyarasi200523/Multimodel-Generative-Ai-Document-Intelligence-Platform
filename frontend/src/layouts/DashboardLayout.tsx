import React, { useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  Bell,
  CheckCircle2,
  ChevronDown,
  FileCheck2,
  FileDiff,
  FileSearch,
  FolderOpen,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquareText,
  Scale,
  Search,
  Settings,
  Sparkles,
  UploadCloud,
  X,
} from "lucide-react";
import { useAuth } from "../hooks/useAuth";
import { documentsApi } from "../services/api";
import { ProcessingJob } from "../types";

export type NavSection =
  | "overview"
  | "library"
  | "upload"
  | "chat"
  | "analysis"
  | "compare"
  | "contracts"
  | "search"
  | "analytics"
  | "evaluation"
  | "settings";

const NAV_ITEMS: Array<{ id: NavSection; label: string; icon: React.ReactNode }> = [
  { id: "overview", label: "Overview", icon: <LayoutDashboard className="w-4 h-4" /> },
  { id: "library", label: "Document Library", icon: <FolderOpen className="w-4 h-4" /> },
  { id: "upload", label: "Upload Documents", icon: <UploadCloud className="w-4 h-4" /> },
  { id: "chat", label: "AI Document Chat", icon: <MessageSquareText className="w-4 h-4" /> },
  { id: "analysis", label: "Document Analysis", icon: <FileSearch className="w-4 h-4" /> },
  { id: "compare", label: "Compare Documents", icon: <FileDiff className="w-4 h-4" /> },
  { id: "contracts", label: "Contract Intelligence", icon: <Scale className="w-4 h-4" /> },
  { id: "search", label: "Search & Discovery", icon: <Search className="w-4 h-4" /> },
  { id: "analytics", label: "Reports & Analytics", icon: <BarChart3 className="w-4 h-4" /> },
  { id: "evaluation", label: "Evaluation Center", icon: <FileCheck2 className="w-4 h-4" /> },
  { id: "settings", label: "Settings", icon: <Settings className="w-4 h-4" /> },
];

interface Props {
  activeNav: NavSection;
  onNavigate: (nav: NavSection) => void;
  globalSearch: string;
  onGlobalSearchSubmit: (q: string) => void;
  children: React.ReactNode;
}

export const DashboardLayout: React.FC<Props> = ({
  activeNav,
  onNavigate,
  globalSearch,
  onGlobalSearchSubmit,
  children,
}) => {
  const { user, logout } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [searchInput, setSearchInput] = useState(globalSearch);
  const [jobs, setJobs] = useState<ProcessingJob[]>([]);
  const [notifOpen, setNotifOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);

  useEffect(() => {
    setSearchInput(globalSearch);
  }, [globalSearch]);

  useEffect(() => {
    let mounted = true;
    const fetchJobs = async () => {
      try {
        const res = await documentsApi.jobs(12);
        if (mounted) setJobs(res.data || []);
      } catch {
        // ignore transient polling errors
      }
    };
    fetchJobs();
    const timer = setInterval(fetchJobs, 4000);
    return () => {
      mounted = false;
      clearInterval(timer);
    };
  }, []);

  const activeJobs = jobs.filter((j) => j.status === "queued" || j.status === "processing");
  const recentCompletedOrFailed = jobs.slice(0, 6);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    onGlobalSearchSubmit(searchInput);
  };

  return (
    <div className="min-h-screen flex bg-slate-50 text-slate-900">
      {/* Mobile Backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-950/60 backdrop-blur-sm lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Left Sidebar - Deep Navy / Charcoal */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-navy-900 text-slate-200 flex flex-col border-r border-slate-800/80 transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="h-16 px-5 flex items-center justify-between border-b border-slate-800/80">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-blue-500 to-violet-600 flex items-center justify-center shadow-lg shadow-blue-600/25">
              <Sparkles className="w-5 h-5 text-white" />
            </div>
            <div>
              <div className="text-sm font-bold tracking-tight text-white">DocuSphere AI</div>
              <div className="text-[10px] font-medium text-slate-400 uppercase tracking-wider">
                Document Intelligence
              </div>
            </div>
          </div>
          <button onClick={() => setSidebarOpen(false)} className="lg:hidden text-slate-400 hover:text-white">
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {NAV_ITEMS.map((item) => {
            const isActive = activeNav === item.id;
            return (
              <button
                key={item.id}
                onClick={() => {
                  onNavigate(item.id);
                  setSidebarOpen(false);
                }}
                className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                  isActive
                    ? "bg-gradient-to-r from-blue-600 to-violet-600 text-white shadow-md shadow-blue-600/20"
                    : "text-slate-300 hover:bg-navy-800 hover:text-white"
                }`}
              >
                <span className={isActive ? "text-white" : "text-slate-400"}>{item.icon}</span>
                <span className="truncate">{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-800/80">
          <div className="rounded-xl bg-navy-800/90 border border-slate-700/60 p-3">
            <div className="flex items-center justify-between text-xs font-semibold text-slate-300">
              <span>Pipeline Engine</span>
              <span className="flex items-center gap-1 text-emerald-400">
                <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
                Live
              </span>
            </div>
            <p className="mt-1 text-[11px] text-slate-400">
              {activeJobs.length > 0
                ? `${activeJobs.length} job(s) running`
                : "OCR, Vector RAG & Diff Ready"}
            </p>
          </div>
        </div>
      </aside>

      {/* Main Content Shell */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Navigation Bar */}
        <header className="h-16 bg-white/90 backdrop-blur-md border-b border-slate-200/80 sticky top-0 z-20 px-4 lg:px-6 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 flex-1 max-w-xl">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-lg text-slate-600 hover:bg-slate-100"
            >
              <Menu className="w-5 h-5" />
            </button>
            <form onSubmit={handleSearch} className="relative flex-1">
              <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                placeholder="Global search across documents, clauses, entities..."
                className="w-full pl-10 pr-4 py-2 text-sm bg-slate-100/80 border border-slate-200/80 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:bg-white transition-all"
              />
            </form>
          </div>

          <div className="flex items-center gap-3">
            {/* Processing Status Pill */}
            <button
              onClick={() => onNavigate("upload")}
              className={`hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs font-semibold border transition-colors ${
                activeJobs.length > 0
                  ? "bg-blue-50 text-blue-700 border-blue-200"
                  : "bg-slate-50 text-slate-600 border-slate-200 hover:bg-slate-100"
              }`}
            >
              <Activity className={`w-3.5 h-3.5 ${activeJobs.length > 0 ? "animate-spin text-blue-600" : "text-emerald-600"}`} />
              {activeJobs.length > 0 ? `Processing (${activeJobs.length})` : "Idle • Ready"}
            </button>

            {/* Notifications */}
            <div className="relative">
              <button
                onClick={() => {
                  setNotifOpen(!notifOpen);
                  setProfileOpen(false);
                }}
                className="relative p-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-600"
                title="Processing Notifications"
              >
                <Bell className="w-4 h-4" />
                {activeJobs.length > 0 && (
                  <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-blue-600 text-white text-[10px] font-bold flex items-center justify-center">
                    {activeJobs.length}
                  </span>
                )}
              </button>
              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 bg-white rounded-2xl shadow-xl border border-slate-200 p-3 z-50">
                  <div className="flex items-center justify-between pb-2 mb-2 border-b border-slate-100">
                    <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                      Processing Activity
                    </span>
                    <button onClick={() => setNotifOpen(false)} className="text-xs text-blue-600 font-medium">
                      Close
                    </button>
                  </div>
                  {recentCompletedOrFailed.length === 0 ? (
                    <p className="text-xs text-slate-500 py-4 text-center">No recent processing events yet.</p>
                  ) : (
                    <div className="space-y-2 max-h-64 overflow-y-auto">
                      {recentCompletedOrFailed.map((j) => (
                        <div key={j.job_uid} className="p-2.5 rounded-xl bg-slate-50 border border-slate-100 text-xs">
                          <div className="flex items-center justify-between font-semibold text-slate-800">
                            <span>Doc #{j.document_id}</span>
                            <span className="flex items-center gap-1 text-[11px] capitalize">
                              {j.status === "completed" && <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500" />}
                              {j.status} ({j.progress}%)
                            </span>
                          </div>
                          <p className="text-slate-500 mt-0.5 truncate">{j.current_stage}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* User Profile Dropdown */}
            <div className="relative">
              <button
                onClick={() => {
                  setProfileOpen(!profileOpen);
                  setNotifOpen(false);
                }}
                className="flex items-center gap-2.5 pl-2 pr-3 py-1.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50"
              >
                <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-blue-600 to-violet-600 text-white text-xs font-bold flex items-center justify-center">
                  {user?.full_name?.slice(0, 2).toUpperCase() || "AI"}
                </div>
                <div className="hidden md:block text-left">
                  <div className="text-xs font-semibold text-slate-800 leading-tight">{user?.full_name}</div>
                  <div className="text-[10px] text-slate-500 leading-tight">{user?.role}</div>
                </div>
                <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
              </button>
              {profileOpen && (
                <div className="absolute right-0 mt-2 w-60 bg-white rounded-2xl shadow-xl border border-slate-200 p-2 z-50">
                  <div className="px-3 py-2 border-b border-slate-100">
                    <p className="text-xs font-bold text-slate-900 truncate">{user?.full_name}</p>
                    <p className="text-[11px] text-slate-500 truncate">{user?.email}</p>
                    <p className="text-[11px] text-violet-600 font-medium mt-0.5">{user?.organization}</p>
                  </div>
                  <button
                    onClick={() => {
                      setProfileOpen(false);
                      onNavigate("settings");
                    }}
                    className="w-full flex items-center gap-2 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 rounded-xl mt-1"
                  >
                    <Settings className="w-3.5 h-3.5" />
                    Platform Settings
                  </button>
                  <button
                    onClick={logout}
                    className="w-full flex items-center gap-2 px-3 py-2 text-xs font-semibold text-rose-600 hover:bg-rose-50 rounded-xl"
                  >
                    <LogOut className="w-3.5 h-3.5" />
                    Sign Out
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Workspace Viewport */}
        <main className="flex-1 p-4 lg:p-6 max-w-[1600px] w-full mx-auto">{children}</main>
      </div>
    </div>
  );
};
