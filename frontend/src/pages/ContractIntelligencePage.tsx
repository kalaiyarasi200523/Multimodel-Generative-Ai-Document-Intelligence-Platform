import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  FileWarning,
  Loader2,
  Scale,
  ShieldAlert,
} from "lucide-react";
import { analysisApi, documentsApi } from "../services/api";
import { ContractReport, DocumentItem } from "../types";
import { Card, EmptyState, ModeBadge } from "../components/UI";

export const ContractIntelligencePage: React.FC = () => {
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [v1Id, setV1Id] = useState<number | "">("");
  const [v2Id, setV2Id] = useState<number | "">("");
  const [v3Id, setV3Id] = useState<number | "">("");
  const [analyzing, setAnalyzing] = useState(false);
  const [report, setReport] = useState<ContractReport | null>(null);
  const [history, setHistory] = useState<ContractReport[]>([]);
  const [filterType, setFilterType] = useState("All");
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([documentsApi.list({ status: "completed" }), analysisApi.contractHistory()]).then(([dRes, hRes]) => {
      const list: DocumentItem[] = dRes.data || [];
      setDocs(list);
      const agreements = list.filter((d) =>
        d.original_filename.toLowerCase().includes("agreement") || d.category === "Business Agreement"
      );
      const prefill = agreements.length >= 3 ? agreements : list;
      if (prefill.length >= 3) {
        setV1Id(prefill[0].id);
        setV2Id(prefill[1].id);
        setV3Id(prefill[2].id);
      }
      const hist: ContractReport[] = hRes.data || [];
      setHistory(hist);
      if (hist.length > 0) setReport(hist[0]);
    });
  }, []);

  const handleAnalyze = async () => {
    if (!v1Id || !v2Id || !v3Id) {
      setError("Select Version 1, Version 2, and Version 3 agreements.");
      return;
    }
    setError("");
    setAnalyzing(true);
    try {
      const res = await analysisApi.analyzeThreeContracts({
        version1_doc_id: Number(v1Id),
        version2_doc_id: Number(v2Id),
        version3_doc_id: Number(v3Id),
      });
      setReport(res.data);
      setHistory((prev) => [res.data, ...prev]);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Three-version analysis failed.");
    } finally {
      setAnalyzing(false);
    }
  };

  const exportMarkdownReport = () => {
    if (!report) return;
    const rep = report.consolidated_report;
    const lines = [
      `# ${report.title}`,
      `Generated: ${new Date(report.created_at).toLocaleString()} | Mode: ${report.generation_mode}`,
      "",
      "## Executive Summary",
      rep.executive_summary,
      "",
      `> **Disclaimer:** ${rep.legal_disclaimer}`,
      "",
      "## Contradictions Detected",
      ...(rep.contradictions.length
        ? rep.contradictions.map((c) => `- **${c.clause_name}** (${c.severity}): ${c.explanation} [${c.source_document}]`)
        : ["- None detected"]),
      "",
      "## Missing Information",
      ...(rep.missing_information.length
        ? rep.missing_information.map((m) => `- **${m.clause_name}**: ${m.explanation} [${m.source_document}]`)
        : ["- None detected"]),
      "",
      "## Risk Observations (Non-Legal Conclusion)",
      ...rep.risk_observations.map((r) => `- ${r}`),
      "",
      "## Structured Clause Comparison Table",
      "| Clause Name | Change Type | Severity | Explanation | Source |",
      "|---|---|---|---|---|",
      ...report.comparison_table.map(
        (r) => `| ${r.clause_name} | ${r.change_type} | ${r.severity} | ${r.explanation.replace(/\|/g, "/")} | ${r.source_document} |`
      ),
    ];
    const blob = new Blob([lines.join("\n")], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `contract_intelligence_report_${report.id}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const rows = report?.comparison_table || [];
  const filteredRows =
    filterType === "All"
      ? rows
      : rows.filter((r) => r.change_type.toLowerCase().includes(filterType.toLowerCase()));

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">
            Contract Intelligence — 3-Version Agreement Analysis
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Detect modified clauses, missing information, financial/payment shifts, and contradictory statements across three agreement versions.
          </p>
        </div>
        {report && (
          <button
            onClick={exportMarkdownReport}
            className="px-4 py-2 rounded-xl border border-slate-200 bg-white text-xs font-semibold text-slate-700 hover:bg-slate-50 flex items-center gap-2 self-start"
          >
            <Download className="w-4 h-4" />
            Export Report (.md)
          </button>
        )}
      </div>

      {/* Version Selector */}
      <Card className="p-5 space-y-4">
        {docs.length < 2 ? (
          <EmptyState
            icon={<Scale className="w-7 h-7" />}
            title="Upload Agreement Versions First"
            description="Upload three versions of a business agreement (PDF or DOCX) in Upload Documents to run 3-version contract intelligence."
          />
        ) : (
          <>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {[
                { label: "Agreement Version 1 (Baseline)", value: v1Id, setter: setV1Id },
                { label: "Agreement Version 2 (Revision)", value: v2Id, setter: setV2Id },
                { label: "Agreement Version 3 (Final / Latest)", value: v3Id, setter: setV3Id },
              ].map((sel) => (
                <div key={sel.label}>
                  <label className="block text-xs font-bold text-slate-700 mb-1.5">{sel.label}</label>
                  <select
                    value={sel.value}
                    onChange={(e) => sel.setter(Number(e.target.value))}
                    className="w-full px-3 py-2.5 text-sm border border-slate-200 rounded-xl bg-white"
                  >
                    <option value="">Select document...</option>
                    {docs.map((d) => (
                      <option key={d.id} value={d.id}>
                        {d.original_filename} ({d.file_type.toUpperCase()})
                      </option>
                    ))}
                  </select>
                </div>
              ))}
            </div>
            {error && <p className="text-xs text-rose-600 font-medium">{error}</p>}
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="text-xs text-slate-500">
                Outputs separate factual textual differences from non-binding risk observations.
              </div>
              <button
                onClick={handleAnalyze}
                disabled={analyzing || !v1Id || !v2Id || !v3Id}
                className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 hover:from-blue-700 hover:to-violet-700 text-white text-xs font-semibold flex items-center gap-2 shadow-md disabled:opacity-50"
              >
                {analyzing ? <Loader2 className="w-4 h-4 animate-spin" /> : <Scale className="w-4 h-4" />}
                Analyze 3 Agreement Versions
              </button>
            </div>
          </>
        )}
      </Card>

      {report && (
        <div className="space-y-6">
          {/* Summary Counts */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            {[
              { label: "Clauses Analyzed", val: report.consolidated_report.summary_counts.total_clauses_analyzed, cls: "text-slate-900" },
              { label: "Modified Clauses", val: report.consolidated_report.summary_counts.modified, cls: "text-amber-600" },
              { label: "Missing / Partial", val: report.consolidated_report.summary_counts.missing_or_partial, cls: "text-violet-600" },
              { label: "Contradictions", val: report.consolidated_report.summary_counts.contradictions, cls: "text-rose-600" },
              { label: "Financial Diffs", val: report.consolidated_report.summary_counts.financial_changes, cls: "text-emerald-600" },
              { label: "Contractual Diffs", val: report.consolidated_report.summary_counts.contractual_changes, cls: "text-blue-600" },
            ].map((c) => (
              <Card key={c.label} className="p-4">
                <p className="text-[11px] font-bold uppercase text-slate-500">{c.label}</p>
                <p className={`text-2xl font-extrabold mt-1 ${c.cls}`}>{c.val}</p>
              </Card>
            ))}
          </div>

          {/* Executive Summary & Disclaimer */}
          <Card className="p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg font-bold text-slate-900">Consolidated Change Report</h2>
              <ModeBadge mode={report.generation_mode} />
            </div>
            <p className="text-sm text-slate-700 leading-relaxed">{report.consolidated_report.executive_summary}</p>
            <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 flex items-start gap-2.5 text-xs text-amber-900">
              <ShieldAlert className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
              <div>
                <strong>Interpretation Boundary:</strong> {report.consolidated_report.legal_disclaimer}
              </div>
            </div>

            {report.consolidated_report.insufficient_evidence_notices?.length > 0 && (
              <div className="p-3.5 rounded-xl bg-slate-100 border border-slate-200 text-xs text-slate-700 space-y-1">
                <p className="font-bold">Insufficient Evidence Notices:</p>
                {report.consolidated_report.insufficient_evidence_notices.map((n, i) => (
                  <p key={i}>• {n}</p>
                ))}
              </div>
            )}
          </Card>

          {/* Contradictions & Risk Observations */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card className="p-5 space-y-3">
              <h3 className="text-sm font-bold text-rose-700 flex items-center gap-2">
                <AlertTriangle className="w-4 h-4" />
                Contradictions Detected ({report.consolidated_report.contradictions.length})
              </h3>
              {report.consolidated_report.contradictions.length === 0 ? (
                <p className="text-xs text-slate-400">No direct contradictions detected across clauses.</p>
              ) : (
                report.consolidated_report.contradictions.map((c, i) => (
                  <div key={i} className="p-3.5 rounded-xl bg-rose-50/70 border border-rose-200 text-xs space-y-1">
                    <div className="flex items-center justify-between font-bold text-rose-900">
                      <span>{c.clause_name}</span>
                      <span className="px-2 py-0.5 rounded bg-rose-600 text-white text-[10px]">{c.severity}</span>
                    </div>
                    <p className="text-rose-800">{c.explanation}</p>
                    <p className="text-[11px] text-slate-600">Evidence: {c.source_document}</p>
                  </div>
                ))
              )}
            </Card>

            <Card className="p-5 space-y-3">
              <h3 className="text-sm font-bold text-violet-700 flex items-center gap-2">
                <FileWarning className="w-4 h-4" />
                Automated Risk Observations &amp; Missing Info
              </h3>
              <div className="space-y-2 max-h-72 overflow-y-auto">
                {report.consolidated_report.risk_observations.map((obs, i) => (
                  <div key={i} className="p-3 rounded-xl bg-violet-50/60 border border-violet-200 text-xs text-slate-800">
                    {obs}
                  </div>
                ))}
              </div>
            </Card>
          </div>

          {/* Structured 3-Version Comparison Table */}
          <Card className="overflow-hidden">
            <div className="px-5 py-4 border-b border-slate-200 flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-base font-bold text-slate-900">Structured 3-Version Clause Comparison Table</h3>
                <p className="text-xs text-slate-500">Side-by-side clause evolution with severity and source page evidence</p>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {["All", "Contradiction", "Modified", "Missing", "Unchanged"].map((f) => (
                  <button
                    key={f}
                    onClick={() => setFilterType(f)}
                    className={`px-3 py-1 rounded-lg text-xs font-semibold border ${
                      filterType === f
                        ? "bg-blue-600 text-white border-blue-600"
                        : "bg-white text-slate-600 border-slate-200 hover:bg-slate-50"
                    }`}
                  >
                    {f}
                  </button>
                ))}
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                    <th className="px-4 py-3 min-w-[150px]">Clause Name</th>
                    <th className="px-4 py-3 min-w-[210px]">Version 1 Content</th>
                    <th className="px-4 py-3 min-w-[210px]">Version 2 Content</th>
                    <th className="px-4 py-3 min-w-[210px]">Version 3 Content</th>
                    <th className="px-4 py-3 min-w-[130px]">Change &amp; Severity</th>
                    <th className="px-4 py-3 min-w-[200px]">Explanation &amp; Source</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 align-top">
                  {filteredRows.map((row, idx) => {
                    const isContra = row.change_type.includes("Contradiction");
                    const isMissing = row.change_type.includes("Missing") || row.change_type.includes("Partial");
                    return (
                      <tr key={idx} className={isContra ? "bg-rose-50/40" : isMissing ? "bg-violet-50/30" : "bg-white"}>
                        <td className="px-4 py-3 font-bold text-slate-900">{row.clause_name}</td>
                        <td className="px-4 py-3 text-slate-700 whitespace-pre-wrap">{row.version_1_content}</td>
                        <td className="px-4 py-3 text-slate-700 whitespace-pre-wrap">{row.version_2_content}</td>
                        <td className="px-4 py-3 text-slate-700 whitespace-pre-wrap">{row.version_3_content}</td>
                        <td className="px-4 py-3 space-y-1">
                          <span
                            className={`inline-block px-2 py-0.5 rounded font-semibold ${
                              isContra
                                ? "bg-rose-100 text-rose-800"
                                : isMissing
                                ? "bg-violet-100 text-violet-800"
                                : row.change_type === "Unchanged"
                                ? "bg-emerald-50 text-emerald-700"
                                : "bg-amber-100 text-amber-800"
                            }`}
                          >
                            {row.change_type}
                          </span>
                          <div className="text-[11px] font-bold text-slate-500">Severity: {row.severity}</div>
                        </td>
                        <td className="px-4 py-3 text-slate-600 space-y-1">
                          <p>{row.explanation}</p>
                          <p className="text-[11px] font-semibold text-blue-700">
                            {row.source_document} (p.{row.page_number})
                          </p>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
};
