import React from "react";
import { Loader2 } from "lucide-react";

export const Card: React.FC<{
  children: React.ReactNode;
  className?: string;
}> = ({ children, className = "" }) => (
  <div className={`bg-white rounded-2xl border border-slate-200/80 shadow-sm ${className}`}>
    {children}
  </div>
);

export const StatusPill: React.FC<{ status: string }> = ({ status }) => {
  const s = status.toLowerCase();
  const styles: Record<string, string> = {
    completed: "bg-emerald-50 text-emerald-700 border-emerald-200",
    processing: "bg-blue-50 text-blue-700 border-blue-200 animate-pulse",
    queued: "bg-amber-50 text-amber-700 border-amber-200",
    failed: "bg-rose-50 text-rose-700 border-rose-200",
    insufficient_evidence: "bg-amber-50 text-amber-700 border-amber-200",
  };
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border capitalize ${
        styles[s] || "bg-slate-100 text-slate-700 border-slate-200"
      }`}
    >
      {status.replace("_", " ")}
    </span>
  );
};

export const ModeBadge: React.FC<{ mode?: string | null }> = ({ mode }) => {
  if (!mode) return null;
  const isFallback = mode === "local_grounded_fallback";
  return (
    <span
      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-semibold border ${
        isFallback
          ? "bg-violet-50 text-violet-700 border-violet-200"
          : "bg-blue-50 text-blue-700 border-blue-200"
      }`}
    >
      <span className={`w-1.5 h-1.5 rounded-full ${isFallback ? "bg-violet-500" : "bg-blue-500"}`} />
      {isFallback ? "Grounded Local Fallback" : `AI Model (${mode})`}
    </span>
  );
};

export const StatCard: React.FC<{
  title: string;
  value: string | number;
  subtitle?: string;
  icon: React.ReactNode;
  accent?: "blue" | "violet" | "emerald" | "amber";
}> = ({ title, value, subtitle, icon, accent = "blue" }) => {
  const accentMap = {
    blue: "from-blue-500/10 to-indigo-500/10 text-blue-600 border-blue-100",
    violet: "from-violet-500/10 to-purple-500/10 text-violet-600 border-violet-100",
    emerald: "from-emerald-500/10 to-teal-500/10 text-emerald-600 border-emerald-100",
    amber: "from-amber-500/10 to-orange-500/10 text-amber-600 border-amber-100",
  };
  return (
    <Card className="p-5 hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">{title}</p>
          <p className="mt-2 text-2xl font-bold text-slate-900 tracking-tight">{value}</p>
          {subtitle && <p className="mt-1 text-xs text-slate-500">{subtitle}</p>}
        </div>
        <div className={`p-3 rounded-xl bg-gradient-to-br border ${accentMap[accent]}`}>{icon}</div>
      </div>
    </Card>
  );
};

export const LoadingSpinner: React.FC<{ label?: string }> = ({ label = "Loading..." }) => (
  <div className="flex flex-col items-center justify-center py-12 text-slate-500 gap-2">
    <Loader2 className="w-7 h-7 animate-spin text-blue-600" />
    <p className="text-sm font-medium">{label}</p>
  </div>
);

export const EmptyState: React.FC<{
  icon: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}> = ({ icon, title, description, action }) => (
  <div className="flex flex-col items-center justify-center text-center py-14 px-6 border-2 border-dashed border-slate-200 rounded-2xl bg-slate-50/50">
    <div className="p-3.5 rounded-2xl bg-white shadow-sm border border-slate-200 text-slate-500 mb-3">{icon}</div>
    <h3 className="text-base font-semibold text-slate-900">{title}</h3>
    <p className="mt-1 text-sm text-slate-500 max-w-md">{description}</p>
    {action && <div className="mt-4">{action}</div>}
  </div>
);

export function formatBytes(bytes: number): string {
  if (!bytes) return "0 B";
  const k = 1024;
  const sizes = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(1))} ${sizes[i]}`;
}
