import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Activity, Clock, FileCheck2, ScanText, Table2 } from "lucide-react";
import { analyticsApi } from "../services/api";
import { DashboardAnalytics } from "../types";
import { Card, LoadingSpinner, StatCard } from "../components/UI";

const COLORS = ["#2563EB", "#7C3AED", "#10B981", "#F59E0B", "#0EA5E9", "#EC4899"];

export const AnalyticsPage: React.FC = () => {
  const [data, setData] = useState<DashboardAnalytics | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    analyticsApi
      .dashboard()
      .then((res) => setData(res.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading && !data) return <LoadingSpinner label="Calculating reports & analytics..." />;
  if (!data) return null;

  const { kpis, latest_evaluation } = data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900">Reports &amp; Analytics</h1>
        <p className="text-sm text-slate-500 mt-1">
          Measured throughput, OCR performance, citation coverage, and comparison/contract activity from persisted records.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard
          title="OCR Confidence (Avg)"
          value={kpis.avg_ocr_confidence_pct !== null ? `${kpis.avg_ocr_confidence_pct}%` : "No OCR pages yet"}
          subtitle={`${kpis.ocr_pages_analyzed} scanned page(s) processed`}
          icon={<ScanText className="w-5 h-5" />}
          accent="violet"
        />
        <StatCard
          title="Avg Processing Latency"
          value={kpis.avg_processing_time_ms !== null ? `${kpis.avg_processing_time_ms} ms` : "N/A"}
          subtitle={`${kpis.documents_processed} completed doc(s)`}
          icon={<Clock className="w-5 h-5" />}
          accent="blue"
        />
        <StatCard
          title="Live Citation Coverage"
          value={kpis.live_citation_coverage !== null ? `${kpis.live_citation_coverage}%` : "N/A"}
          subtitle={`${kpis.ai_queries_completed} total AI query(ies)`}
          icon={<FileCheck2 className="w-5 h-5" />}
          accent="emerald"
        />
        <StatCard
          title="Comparisons & Contracts"
          value={kpis.comparisons_count + kpis.contract_analyses_count}
          subtitle={`${kpis.comparisons_count} diffs • ${kpis.contract_analyses_count} 3-ver reports`}
          icon={<Table2 className="w-5 h-5" />}
          accent="amber"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card className="p-5">
          <h2 className="text-base font-bold text-slate-900">Document File Format Breakdown</h2>
          <p className="text-xs text-slate-500 mb-4">Distribution across PDF, DOCX, XLSX, and image uploads</p>
          {data.file_type_distribution.length === 0 ? (
            <div className="h-64 flex items-center justify-center text-sm text-slate-400">No documents uploaded yet.</div>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.file_type_distribution}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="name" tick={{ fontSize: 12, fill: "#475569" }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: "#475569" }} />
                  <Tooltip />
                  <Bar dataKey="value" name="Count" radius={[8, 8, 0, 0]}>
                    {data.file_type_distribution.map((_, idx) => (
                      <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card className="p-5">
          <h2 className="text-base font-bold text-slate-900">Category Distribution</h2>
          <p className="text-xs text-slate-500 mb-4">Automated document intelligence classification</p>
          {data.category_distribution.length === 0 ? (
            <div className="h-64 flex items-center justify-center text-sm text-slate-400">No documents classified yet.</div>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={data.category_distribution}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    outerRadius={85}
                    label
                  >
                    {data.category_distribution.map((_, idx) => (
                      <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>
      </div>

      <Card className="p-6">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <Activity className="w-4 h-4 text-blue-600" />
            <h2 className="text-base font-bold text-slate-900">Latest Measured RAG Evaluation Snapshot</h2>
          </div>
          <span className="text-xs font-semibold text-slate-500">
            {latest_evaluation ? `Run: ${latest_evaluation.run_name}` : "Status: Pending Evaluation"}
          </span>
        </div>
        {!latest_evaluation ? (
          <p className="text-sm text-slate-500">
            No evaluation suite has been executed yet. Visit the <strong>Evaluation Center</strong> to run real test queries and measure retrieval, citation, and hallucination rates.
          </p>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 text-center">
            {[
              { label: "Answer Correctness", val: `${latest_evaluation.answer_correctness}%` },
              { label: "Retrieval Relevance", val: `${latest_evaluation.retrieval_relevance}%` },
              { label: "Citation Correctness", val: `${latest_evaluation.citation_correctness}%` },
              { label: "Evidence Coverage", val: `${latest_evaluation.evidence_coverage}%` },
              { label: "Unsupported Rate", val: `${latest_evaluation.unsupported_answer_rate}%` },
            ].map((m) => (
              <div key={m.label} className="p-3 rounded-xl bg-slate-50 border border-slate-200">
                <p className="text-[11px] font-semibold text-slate-500">{m.label}</p>
                <p className="text-xl font-extrabold text-slate-900 mt-1">{m.val}</p>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
};
