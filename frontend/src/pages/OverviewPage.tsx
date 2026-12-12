import React, { useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  Activity,
  CheckCircle2,
  Clock,
  FileSpreadsheet,
  FileText,
  MessageSquareText,
  Scale,
  Sparkles,
  UploadCloud,
} from "lucide-react";
import { analyticsApi } from "../services/api";
import { DashboardAnalytics } from "../types";
import { Card, LoadingSpinner, StatCard, StatusPill } from "../components/UI";
import { NavSection } from "../layouts/DashboardLayout";

const CHART_COLORS = ["#2563EB", "#7C3AED", "#0EA5E9", "#10B981", "#F59E0B", "#EC4899", "#64748B"];

export const OverviewPage: React.FC<{ onNavigate: (nav: NavSection) => void }> = ({ onNavigate }) => {
  const [data, setData] = useState<DashboardAnalytics | null>(null);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    try {
      const res = await analyticsApi.dashboard();
      setData(res.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    const timer = setInterval(load, 8000);
    return () => clearInterval(timer);
  }, []);

  if (loading && !data) return <LoadingSpinner label="Computing real-time database metrics..." />;
  if (!data) return null;

  const { kpis } = data;

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="rounded-3xl bg-gradient-to-r from-navy-900 via-navy-800 to-slate-900 text-white p-6 lg:p-8 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6 shadow-lg">
        <div>
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-500/15 border border-blue-400/25 text-blue-300 text-xs font-semibold">
            <Sparkles className="w-3.5 h-3.5" />
            Live Workspace Telemetry
          </div>
          <h1 className="mt-3 text-2xl lg:text-3xl font-extrabold tracking-tight">
            Document Intelligence Overview
          </h1>
          <p className="mt-1.5 text-sm text-slate-300 max-w-2xl">
            Every metric below is calculated directly from your persisted database records, OCR pipelines,
            vector embeddings, and verified RAG interactions.
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <button
            onClick={() => onNavigate("upload")}
            className="px-4 py-2.5 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 hover:from-blue-500 hover:to-violet-500 text-sm font-semibold flex items-center gap-2 shadow-md"
          >
            <UploadCloud className="w-4 h-4" />
            Upload Documents
          </button>
          <button
            onClick={() => onNavigate("contracts")}
            className="px-4 py-2.5 rounded-xl bg-white/10 hover:bg-white/15 border border-white/15 text-sm font-semibold flex items-center gap-2"
          >
            <Scale className="w-4 h-4" />
            3-Version Contract AI
          </button>
        </div>
      </div>

      {/* Primary KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
        <StatCard
          title="Total Documents Uploaded"
          value={kpis.total_documents}
          subtitle={`${kpis.tables_extracted} structured table(s) extracted`}
          icon={<FileText className="w-5 h-5" />}
          accent="blue"
        />
        <StatCard
          title="Documents Processed"
          value={kpis.documents_processed}
          subtitle={`${kpis.documents_failed} failed • ${kpis.ocr_pages_analyzed} OCR pages`}
          icon={<CheckCircle2 className="w-5 h-5" />}
          accent="emerald"
        />
        <StatCard
          title="Total Pages Analyzed"
          value={kpis.total_pages_analyzed}
          subtitle={kpis.avg_processing_time_ms !== null ? `Avg ${kpis.avg_processing_time_ms} ms/doc` : "No completed jobs yet"}
          icon={<FileSpreadsheet className="w-5 h-5" />}
          accent="violet"
        />
        <StatCard
          title="AI Queries Completed"
          value={kpis.ai_queries_completed}
          subtitle={`${kpis.grounded_queries_count} evidence-backed answers`}
          icon={<MessageSquareText className="w-5 h-5" />}
          accent="blue"
        />
        <StatCard
          title="Documents Waiting"
          value={kpis.documents_waiting}
          subtitle="Queued or actively processing"
          icon={<Clock className="w-5 h-5" />}
          accent="amber"
        />
        <StatCard
          title="Processing Success Rate"
          value={kpis.processing_success_rate !== null ? `${kpis.processing_success_rate}%` : "N/A"}
          subtitle="Calculated from completed vs failed jobs"
          icon={<Activity className="w-5 h-5" />}
          accent="emerald"
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="p-5 lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-bold text-slate-900">AI Usage &amp; Document Ingestion</h2>
              <p className="text-xs text-slate-500">Daily documents uploaded and RAG queries answered</p>
            </div>
          </div>
          {data.ai_usage_series.length === 0 ? (
            <div className="h-64 flex items-center justify-center text-sm text-slate-400">
              Upload documents or ask AI questions to populate real usage analytics.
            </div>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={data.ai_usage_series}>
                  <defs>
                    <linearGradient id="colorDocs" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#2563EB" stopOpacity={0.28} />
                      <stop offset="95%" stopColor="#2563EB" stopOpacity={0} />
                    </linearGradient>
                    <linearGradient id="colorQueries" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#7C3AED" stopOpacity={0.28} />
                      <stop offset="95%" stopColor="#7C3AED" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#64748B" }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#64748B" }} />
                  <Tooltip />
                  <Area type="monotone" dataKey="documents" name="Documents" stroke="#2563EB" fill="url(#colorDocs)" strokeWidth={2} />
                  <Area type="monotone" dataKey="queries" name="AI Queries" stroke="#7C3AED" fill="url(#colorQueries)" strokeWidth={2} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card className="p-5">
          <h2 className="text-base font-bold text-slate-900">Document Type Distribution</h2>
          <p className="text-xs text-slate-500 mb-4">Auto-classified categories across library</p>
          {data.category_distribution.length === 0 ? (
            <div className="h-64 flex items-center justify-center text-sm text-slate-400 text-center">
              No classified documents yet.
            </div>
          ) : (
            <div className="h-64 flex flex-col">
              <div className="flex-1 min-h-0">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={data.category_distribution}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      innerRadius={48}
                      outerRadius={78}
                      paddingAngle={3}
                    >
                      {data.category_distribution.map((_, idx) => (
                        <Cell key={idx} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="flex flex-wrap gap-2 mt-2">
                {data.category_distribution.map((item, idx) => (
                  <span key={item.name} className="inline-flex items-center gap-1.5 text-[11px] text-slate-600 font-medium">
                    <span
                      className="w-2.5 h-2.5 rounded-full"
                      style={{ backgroundColor: CHART_COLORS[idx % CHART_COLORS.length] }}
                    />
                    {item.name} ({item.value})
                  </span>
                ))}
              </div>
            </div>
          )}
        </Card>
      </div>

      {/* Recent Activity */}
      <Card className="p-5">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-base font-bold text-slate-900">Recent Workspace Activity</h2>
            <p className="text-xs text-slate-500">Latest document ingestion jobs and grounded AI queries</p>
          </div>
          <button
            onClick={() => onNavigate("library")}
            className="text-xs font-semibold text-blue-600 hover:text-blue-700"
          >
            View Document Library →
          </button>
        </div>
        {data.recent_activity.length === 0 ? (
          <p className="text-sm text-slate-500 py-8 text-center">
            No activity recorded yet. Start by uploading PDF, DOCX, XLSX, or scanned image files.
          </p>
        ) : (
          <div className="divide-y divide-slate-100">
            {data.recent_activity.map((act) => (
              <div key={act.id} className="py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div>
                  <p className="text-sm font-semibold text-slate-800">{act.title}</p>
                  <p className="text-xs text-slate-500">{act.detail}</p>
                </div>
                <div className="flex items-center gap-3">
                  <StatusPill status={act.status} />
                  <span className="text-[11px] text-slate-400">
                    {new Date(act.timestamp).toLocaleString()}
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
};
