import React, { useEffect, useState } from "react";
import { FileDiff, Loader2, MinusCircle, PenLine, PlusCircle } from "lucide-react";
import { analysisApi, documentsApi } from "../services/api";
import { ComparisonRecord, DocumentItem } from "../types";
import { Card, EmptyState } from "../components/UI";

export const ComparePage: React.FC = () => {
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [comparing, setComparing] = useState(false);
  const [result, setResult] = useState<ComparisonRecord | null>(null);
  const [history, setHistory] = useState<ComparisonRecord[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([documentsApi.list({ status: "completed" }), analysisApi.compareHistory()]).then(([dRes, hRes]) => {
      setDocs(dRes.data || []);
      const hist = hRes.data || [];
      setHistory(hist);
      if (hist.length > 0) setResult(hist[0]);
    });
  }, []);

  const toggleDoc = (id: number) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : prev.length < 5 ? [...prev, id] : prev
    );
  };

  const handleCompare = async () => {
    if (selectedIds.length < 2) {
      setError("Select at least 2 processed documents to compare.");
      return;
    }
    setError("");
    setComparing(true);
    try {
      const res = await analysisApi.compare(selectedIds);
      setResult(res.data);
      setHistory((prev) => [res.data, ...prev]);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Comparison failed.");
    } finally {
      setComparing(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900">Document Comparison Engine</h1>
        <p className="text-sm text-slate-500 mt-1">
          Compare two or more documents (even across PDF, DOCX, XLSX, or OCR formats) to inspect added, removed, and modified content.
        </p>
      </div>

      {/* Selector Card */}
      <Card className="p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-bold text-slate-900">
              Select 2–5 Documents ({selectedIds.length} selected; first selected is Baseline)
            </h2>
          </div>
          <button
            onClick={handleCompare}
            disabled={comparing || selectedIds.length < 2}
            className="px-4 py-2 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 text-white text-xs font-semibold flex items-center gap-2 shadow-md disabled:opacity-50"
          >
            {comparing ? <Loader2 className="w-4 h-4 animate-spin" /> : <FileDiff className="w-4 h-4" />}
            Run Document Comparison
          </button>
        </div>

        {error && <p className="text-xs text-rose-600 font-medium">{error}</p>}

        {docs.length === 0 ? (
          <EmptyState
            icon={<FileDiff className="w-7 h-7" />}
            title="No processed documents available"
            description="Upload and process at least two documents to run side-by-side comparison."
          />
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
            {docs.map((d) => {
              const orderIdx = selectedIds.indexOf(d.id);
              const selected = orderIdx !== -1;
              return (
                <button
                  key={d.id}
                  onClick={() => toggleDoc(d.id)}
                  className={`p-3 rounded-xl border text-left transition-all ${
                    selected
                      ? "bg-blue-50/70 border-blue-400 ring-1 ring-blue-400"
                      : "bg-white border-slate-200 hover:bg-slate-50"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-bold text-slate-900 truncate">{d.original_filename}</span>
                    {selected && (
                      <span className="px-2 py-0.5 rounded-full bg-blue-600 text-white text-[10px] font-bold shrink-0">
                        {orderIdx === 0 ? "Baseline" : `Compare #${orderIdx}`}
                      </span>
                    )}
                  </div>
                  <p className="text-[11px] text-slate-500 mt-1">
                    {d.file_type.toUpperCase()} • {d.category} • {d.page_count} pg
                  </p>
                </button>
              );
            })}
          </div>
        )}
      </Card>

      {/* Comparison Results */}
      {result && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <Card className="p-4">
              <p className="text-xs font-semibold text-slate-500">Avg Similarity</p>
              <p className="text-2xl font-bold text-blue-600 mt-1">{result.summary.avg_similarity_percentage}%</p>
            </Card>
            <Card className="p-4">
              <p className="text-xs font-semibold text-emerald-700">Added Blocks</p>
              <p className="text-2xl font-bold text-emerald-600 mt-1">+{result.summary.total_added_blocks}</p>
            </Card>
            <Card className="p-4">
              <p className="text-xs font-semibold text-rose-700">Removed Blocks</p>
              <p className="text-2xl font-bold text-rose-600 mt-1">-{result.summary.total_removed_blocks}</p>
            </Card>
            <Card className="p-4">
              <p className="text-xs font-semibold text-amber-700">Modified Blocks</p>
              <p className="text-2xl font-bold text-amber-600 mt-1">~{result.summary.total_modified_blocks}</p>
            </Card>
          </div>

          {result.diff_details.pairwise.map((pair, idx) => (
            <Card key={idx} className="p-6 space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-100">
                <div>
                  <h3 className="text-base font-bold text-slate-900">
                    {pair.base_document.name} <span className="text-slate-400">vs</span> {pair.target_document.name}
                  </h3>
                  <p className="text-xs text-slate-500">
                    Similarity: {pair.similarity_percentage}% • Tables: {pair.table_count_change.base_tables} →{" "}
                    {pair.table_count_change.target_tables}
                  </p>
                </div>
              </div>

              {/* Financial / Date / Entity Changes */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
                <div className="p-3 rounded-xl bg-slate-50 border border-slate-200">
                  <p className="font-bold text-slate-800 mb-1">Financial Value Changes</p>
                  <p className="text-rose-600">
                    Removed: {pair.financial_changes.only_in_base.join(", ") || "None"}
                  </p>
                  <p className="text-emerald-700 mt-1">
                    Added: {pair.financial_changes.only_in_target.join(", ") || "None"}
                  </p>
                </div>
                <div className="p-3 rounded-xl bg-slate-50 border border-slate-200">
                  <p className="font-bold text-slate-800 mb-1">Date &amp; Window Changes</p>
                  <p className="text-rose-600">Removed: {pair.date_changes.only_in_base.join(", ") || "None"}</p>
                  <p className="text-emerald-700 mt-1">Added: {pair.date_changes.only_in_target.join(", ") || "None"}</p>
                </div>
                <div className="p-3 rounded-xl bg-slate-50 border border-slate-200">
                  <p className="font-bold text-slate-800 mb-1">Entity / Party Changes</p>
                  <p className="text-rose-600">Removed: {pair.entity_changes.only_in_base.join(", ") || "None"}</p>
                  <p className="text-emerald-700 mt-1">Added: {pair.entity_changes.only_in_target.join(", ") || "None"}</p>
                </div>
              </div>

              {/* Side-by-side Modified */}
              {pair.modified.length > 0 && (
                <div className="space-y-2">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-amber-700 flex items-center gap-1.5">
                    <PenLine className="w-3.5 h-3.5" />
                    Modified Paragraphs ({pair.modified.length})
                  </h4>
                  <div className="space-y-2">
                    {pair.modified.map((m, mIdx) => (
                      <div key={mIdx} className="grid grid-cols-1 md:grid-cols-2 gap-2 text-xs">
                        <div className="p-3 rounded-xl bg-rose-50/70 border border-rose-200 text-slate-800">
                          <div className="text-[10px] font-bold text-rose-700 mb-1">
                            Baseline (Page {m.base_page})
                          </div>
                          {m.base_text}
                        </div>
                        <div className="p-3 rounded-xl bg-amber-50/70 border border-amber-200 text-slate-800">
                          <div className="text-[10px] font-bold text-amber-800 mb-1">
                            Modified (Page {m.target_page} • {Math.round(m.similarity * 100)}% match)
                          </div>
                          {m.target_text}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Added & Removed */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-emerald-700 flex items-center gap-1.5">
                    <PlusCircle className="w-3.5 h-3.5" />
                    Added Content ({pair.added.length})
                  </h4>
                  {pair.added.length === 0 ? (
                    <p className="text-xs text-slate-400">No added blocks.</p>
                  ) : (
                    pair.added.map((a, i) => (
                      <div key={i} className="p-3 rounded-xl bg-emerald-50/70 border border-emerald-200 text-xs text-slate-800">
                        <span className="text-[10px] font-bold text-emerald-700 block mb-0.5">
                          Page {a.target_page} • {a.section}
                        </span>
                        {a.text}
                      </div>
                    ))
                  )}
                </div>
                <div className="space-y-2">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-rose-700 flex items-center gap-1.5">
                    <MinusCircle className="w-3.5 h-3.5" />
                    Removed Content ({pair.removed.length})
                  </h4>
                  {pair.removed.length === 0 ? (
                    <p className="text-xs text-slate-400">No removed blocks.</p>
                  ) : (
                    pair.removed.map((r, i) => (
                      <div key={i} className="p-3 rounded-xl bg-rose-50/70 border border-rose-200 text-xs text-slate-800">
                        <span className="text-[10px] font-bold text-rose-700 block mb-0.5">
                          Page {r.base_page} • {r.section}
                        </span>
                        {r.text}
                      </div>
                    ))
                  )}
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};
