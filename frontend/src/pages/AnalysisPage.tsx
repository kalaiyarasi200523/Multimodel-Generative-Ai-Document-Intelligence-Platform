import React, { useEffect, useState } from "react";
import { Building2, Calendar, DollarSign, FileSearch, Loader2, Sparkles, Tag, Users } from "lucide-react";
import { analysisApi, documentsApi } from "../services/api";
import { DocumentItem, DocumentMetadata } from "../types";
import { Card, EmptyState, LoadingSpinner, ModeBadge } from "../components/UI";

export const AnalysisPage: React.FC<{ initialDocId?: number | null }> = ({ initialDocId }) => {
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(initialDocId || null);
  const [loading, setLoading] = useState(true);
  const [summarizing, setSummarizing] = useState(false);
  const [summaryData, setSummaryData] = useState<{
    summary: string;
    key_points: string[];
    generation_mode: string;
  } | null>(null);
  const [extraction, setExtraction] = useState<{
    category: string;
    classification_confidence: number;
    metadata: DocumentMetadata;
    tables_count: number;
    ocr_pages_count: number;
  } | null>(null);

  useEffect(() => {
    documentsApi
      .list({ status: "completed" })
      .then((res) => {
        const list: DocumentItem[] = res.data || [];
        setDocs(list);
        if (!selectedId && list.length > 0) setSelectedId(list[0].id);
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (initialDocId) setSelectedId(initialDocId);
  }, [initialDocId]);

  useEffect(() => {
    if (!selectedId) return;
    setSummaryData(null);
    analysisApi.extract(selectedId).then((res) => setExtraction(res.data)).catch(() => setExtraction(null));
    const currentDoc = docs.find((d) => d.id === selectedId);
    if (currentDoc?.summary) {
      setSummaryData({
        summary: currentDoc.summary,
        key_points: [],
        generation_mode: currentDoc.summary_mode || "local_grounded_fallback",
      });
    }
  }, [selectedId, docs]);

  const handleSummarize = async () => {
    if (!selectedId) return;
    setSummarizing(true);
    try {
      const res = await analysisApi.summarize(selectedId, 6);
      setSummaryData(res.data);
    } finally {
      setSummarizing(false);
    }
  };

  if (loading) return <LoadingSpinner label="Loading processed documents..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">Document Analysis &amp; Extraction</h1>
          <p className="text-sm text-slate-500 mt-1">
            Inspect auto-classification, grounded summaries, entities, financial figures, dates, and contract clauses.
          </p>
        </div>
        {docs.length > 0 && (
          <div className="flex items-center gap-3">
            <select
              value={selectedId || ""}
              onChange={(e) => setSelectedId(Number(e.target.value))}
              className="px-3.5 py-2 text-sm border border-slate-200 rounded-xl bg-white font-medium"
            >
              {docs.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.original_filename}
                </option>
              ))}
            </select>
            <button
              onClick={handleSummarize}
              disabled={summarizing || !selectedId}
              className="px-4 py-2 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 text-white text-xs font-semibold flex items-center gap-2 shadow-md disabled:opacity-60"
            >
              {summarizing ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
              Generate Summary
            </button>
          </div>
        )}
      </div>

      {docs.length === 0 ? (
        <EmptyState
          icon={<FileSearch className="w-7 h-7" />}
          title="No processed documents available"
          description="Upload and process a document first to inspect extracted metadata, entities, clauses, and summaries."
        />
      ) : (
        extraction && (
          <div className="space-y-6">
            {/* Summary Card */}
            <Card className="p-6">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
                <h2 className="text-base font-bold text-slate-900">Executive Grounded Summary</h2>
                <div className="flex items-center gap-2">
                  <span className="px-2.5 py-1 rounded-lg bg-blue-50 text-blue-700 text-xs font-semibold border border-blue-200">
                    {extraction.category} ({Math.round(extraction.classification_confidence * 100)}%)
                  </span>
                  {summaryData && <ModeBadge mode={summaryData.generation_mode} />}
                </div>
              </div>
              <p className="text-sm text-slate-700 leading-relaxed">
                {summaryData?.summary || "Click 'Generate Summary' to produce a page-cited summary."}
              </p>
              {summaryData?.key_points && summaryData.key_points.length > 0 && (
                <ul className="mt-4 space-y-1.5 border-t border-slate-100 pt-3">
                  {summaryData.key_points.map((kp, i) => (
                    <li key={i} className="text-xs text-slate-600 flex items-start gap-2">
                      <span className="w-1.5 h-1.5 rounded-full bg-violet-500 mt-1.5 shrink-0" />
                      <span>{kp}</span>
                    </li>
                  ))}
                </ul>
              )}
            </Card>

            {/* Metadata & Entity Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
              <Card className="p-4">
                <div className="flex items-center gap-2 text-xs font-bold uppercase text-slate-500 mb-2">
                  <Tag className="w-4 h-4 text-blue-600" /> Core Metadata
                </div>
                <div className="space-y-1.5 text-xs text-slate-700">
                  <p><strong>Title:</strong> {extraction.metadata.title}</p>
                  <p><strong>Author:</strong> {extraction.metadata.author}</p>
                  <p><strong>Org:</strong> {extraction.metadata.organization}</p>
                  <p><strong>Date:</strong> {extraction.metadata.document_date}</p>
                  <p><strong>Pages:</strong> {extraction.metadata.page_count} ({extraction.ocr_pages_count} OCR)</p>
                </div>
              </Card>

              <Card className="p-4">
                <div className="flex items-center gap-2 text-xs font-bold uppercase text-slate-500 mb-2">
                  <Users className="w-4 h-4 text-violet-600" /> Parties &amp; Orgs
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {(extraction.metadata.parties_involved.length
                    ? extraction.metadata.parties_involved
                    : extraction.metadata.entities.organizations || []
                  ).map((p, i) => (
                    <span key={i} className="px-2 py-1 rounded-lg bg-slate-100 text-xs text-slate-700">
                      {p}
                    </span>
                  ))}
                  {!extraction.metadata.parties_involved.length &&
                    !(extraction.metadata.entities.organizations || []).length && (
                      <span className="text-xs text-slate-400">Not Found</span>
                    )}
                </div>
              </Card>

              <Card className="p-4">
                <div className="flex items-center gap-2 text-xs font-bold uppercase text-slate-500 mb-2">
                  <DollarSign className="w-4 h-4 text-emerald-600" /> Financial Figures
                </div>
                <div className="flex flex-wrap gap-1.5 max-h-36 overflow-y-auto">
                  {extraction.metadata.financial_amounts.length > 0 ? (
                    extraction.metadata.financial_amounts.map((amt, i) => (
                      <span
                        key={i}
                        className="px-2 py-1 rounded-lg bg-emerald-50 text-emerald-700 border border-emerald-200 text-xs font-semibold"
                      >
                        {amt}
                      </span>
                    ))
                  ) : (
                    <span className="text-xs text-slate-400">Not Found</span>
                  )}
                </div>
              </Card>

              <Card className="p-4">
                <div className="flex items-center gap-2 text-xs font-bold uppercase text-slate-500 mb-2">
                  <Calendar className="w-4 h-4 text-amber-600" /> Contract Dates &amp; Terms
                </div>
                <div className="space-y-1 max-h-36 overflow-y-auto text-xs text-slate-700">
                  {extraction.metadata.contract_dates.length > 0 ? (
                    extraction.metadata.contract_dates.map((cd, i) => (
                      <div key={i} className="p-1.5 rounded bg-amber-50/60 border border-amber-100">
                        {cd}
                      </div>
                    ))
                  ) : (
                    <span className="text-xs text-slate-400">Not Found</span>
                  )}
                </div>
              </Card>
            </div>

            {/* Extracted Clauses */}
            <Card className="p-6">
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-2">
                  <Building2 className="w-4 h-4 text-blue-600" />
                  <h2 className="text-base font-bold text-slate-900">
                    Detected Clauses &amp; Sections ({extraction.metadata.clauses.length})
                  </h2>
                </div>
              </div>
              {extraction.metadata.clauses.length === 0 ? (
                <p className="text-xs text-slate-400">No numbered/structured clauses detected in this document.</p>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {extraction.metadata.clauses.map((cl, idx) => (
                    <div key={idx} className="p-4 rounded-xl border border-slate-200 bg-slate-50/70">
                      <div className="flex items-center justify-between gap-2 mb-1.5">
                        <span className="text-xs font-bold text-slate-900">{cl.clause_name}</span>
                        <span className="text-[11px] font-semibold px-2 py-0.5 rounded bg-white border border-slate-200 text-slate-600">
                          Page {cl.page_number}
                        </span>
                      </div>
                      <p className="text-xs text-slate-600 leading-relaxed whitespace-pre-wrap">{cl.content}</p>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>
        )
      )}
    </div>
  );
};
