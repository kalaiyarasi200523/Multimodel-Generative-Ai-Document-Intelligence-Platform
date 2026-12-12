import React, { useEffect, useState } from "react";
import {
  Download,
  Eye,
  FileText,
  RefreshCw,
  Search,
  Sparkles,
  Table2,
  Trash2,
  X,
} from "lucide-react";
import { documentsApi } from "../services/api";
import { DocumentDetail, DocumentItem } from "../types";
import { Card, EmptyState, LoadingSpinner, StatusPill, formatBytes } from "../components/UI";

const CATEGORIES = [
  "All",
  "Business Agreement",
  "Legal Document",
  "Financial Report",
  "Invoice",
  "Research Paper",
  "General Report",
  "Other",
];

export const LibraryPage: React.FC<{ onAnalyzeDoc?: (docId: number) => void }> = ({ onAnalyzeDoc }) => {
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("All");
  const [fileType, setFileType] = useState("All");
  const [previewDoc, setPreviewDoc] = useState<DocumentDetail | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [previewTab, setPreviewTab] = useState<"extracted" | "file" | "metadata">("extracted");

  const loadDocs = async () => {
    try {
      const res = await documentsApi.list({
        q: search || undefined,
        category: category !== "All" ? category : undefined,
        file_type: fileType !== "All" ? fileType : undefined,
      });
      setDocs(res.data || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDocs();
  }, [category, fileType]);

  const openPreview = async (docId: number) => {
    const res = await documentsApi.detail(docId);
    setPreviewDoc(res.data);
    setPreviewTab("extracted");
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl(null);
    const ext = (res.data.file_type || "").toLowerCase();
    if (["pdf", "png", "jpg", "jpeg"].includes(ext)) {
      try {
        const blobRes = await documentsApi.previewBlob(docId);
        const url = URL.createObjectURL(blobRes.data);
        setPreviewUrl(url);
      } catch {
        setPreviewUrl(null);
      }
    }
  };

  const handleDownload = async (doc: DocumentItem) => {
    const res = await documentsApi.downloadBlob(doc.id);
    const url = URL.createObjectURL(res.data);
    const a = document.createElement("a");
    a.href = url;
    a.download = doc.original_filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDelete = async (doc: DocumentItem) => {
    if (!window.confirm(`Delete "${doc.original_filename}" and its vector index chunks?`)) return;
    await documentsApi.delete(doc.id);
    await loadDocs();
  };

  const handleReprocess = async (docId: number) => {
    await documentsApi.reprocess(docId);
    await loadDocs();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">Document Library</h1>
          <p className="text-sm text-slate-500 mt-1">
            Search, preview, inspect extracted OCR/tables, download, or manage uploaded documents.
          </p>
        </div>
        <button
          onClick={loadDocs}
          className="px-3.5 py-2 rounded-xl border border-slate-200 bg-white text-xs font-semibold text-slate-700 hover:bg-slate-50 flex items-center gap-1.5 self-start"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Refresh Library
        </button>
      </div>

      {/* Filters */}
      <Card className="p-4">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
          <div className="md:col-span-2 relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && loadDocs()}
              placeholder="Search by document name..."
              className="w-full pl-10 pr-4 py-2 text-sm border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500/30"
            />
          </div>
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="px-3 py-2 text-sm border border-slate-200 rounded-xl bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/30"
          >
            {CATEGORIES.map((c) => (
              <option key={c} value={c}>
                Category: {c}
              </option>
            ))}
          </select>
          <select
            value={fileType}
            onChange={(e) => setFileType(e.target.value)}
            className="px-3 py-2 text-sm border border-slate-200 rounded-xl bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/30"
          >
            {["All", "pdf", "docx", "xlsx", "png", "jpg", "jpeg", "tiff"].map((t) => (
              <option key={t} value={t}>
                Format: {t.toUpperCase()}
              </option>
            ))}
          </select>
        </div>
      </Card>

      {/* Table */}
      <Card className="overflow-hidden">
        {loading ? (
          <LoadingSpinner label="Loading document library..." />
        ) : docs.length === 0 ? (
          <div className="p-6">
            <EmptyState
              icon={<FileText className="w-7 h-7" />}
              title="No documents found"
              description="Upload PDF, DOCX, XLSX, or image documents to build your searchable multimodal repository."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                  <th className="px-5 py-3.5">Document</th>
                  <th className="px-4 py-3.5">Type</th>
                  <th className="px-4 py-3.5">Category</th>
                  <th className="px-4 py-3.5">Pages / Tables</th>
                  <th className="px-4 py-3.5">Status</th>
                  <th className="px-4 py-3.5">Uploaded</th>
                  <th className="px-5 py-3.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-sm">
                {docs.map((doc) => (
                  <tr key={doc.id} className="hover:bg-slate-50/70 transition-colors">
                    <td className="px-5 py-3.5">
                      <div className="font-semibold text-slate-900">{doc.original_filename}</div>
                      <div className="text-xs text-slate-400">
                        {formatBytes(doc.file_size)}
                        {doc.ocr_used && ` • OCR (${doc.ocr_pages_count}p)`}
                      </div>
                    </td>
                    <td className="px-4 py-3.5">
                      <span className="px-2 py-0.5 rounded-md bg-slate-100 text-slate-700 text-xs font-bold uppercase">
                        {doc.file_type}
                      </span>
                    </td>
                    <td className="px-4 py-3.5">
                      <span className="text-xs font-semibold text-violet-700 bg-violet-50 px-2.5 py-1 rounded-lg border border-violet-100">
                        {doc.category}
                      </span>
                    </td>
                    <td className="px-4 py-3.5 text-xs text-slate-600">
                      {doc.page_count} pg • {doc.tables_count} tbl
                    </td>
                    <td className="px-4 py-3.5">
                      <StatusPill status={doc.processing_status} />
                    </td>
                    <td className="px-4 py-3.5 text-xs text-slate-500">
                      {new Date(doc.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-5 py-3.5">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          onClick={() => openPreview(doc.id)}
                          title="Preview & Extracted Content"
                          className="p-1.5 rounded-lg text-slate-600 hover:bg-blue-50 hover:text-blue-600"
                        >
                          <Eye className="w-4 h-4" />
                        </button>
                        {onAnalyzeDoc && doc.processing_status === "completed" && (
                          <button
                            onClick={() => onAnalyzeDoc(doc.id)}
                            title="Deep Document Analysis"
                            className="p-1.5 rounded-lg text-slate-600 hover:bg-violet-50 hover:text-violet-600"
                          >
                            <Sparkles className="w-4 h-4" />
                          </button>
                        )}
                        <button
                          onClick={() => handleDownload(doc)}
                          title="Download Original"
                          className="p-1.5 rounded-lg text-slate-600 hover:bg-slate-100"
                        >
                          <Download className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => handleReprocess(doc.id)}
                          title="Reprocess Document"
                          className="p-1.5 rounded-lg text-slate-600 hover:bg-amber-50 hover:text-amber-600"
                        >
                          <RefreshCw className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => handleDelete(doc)}
                          title="Delete Document"
                          className="p-1.5 rounded-lg text-slate-500 hover:bg-rose-50 hover:text-rose-600"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Preview Modal */}
      {previewDoc && (
        <div className="fixed inset-0 z-50 bg-slate-950/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-3xl shadow-2xl border border-slate-200 w-full max-w-5xl max-h-[90vh] flex flex-col overflow-hidden">
            <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between gap-4">
              <div>
                <h3 className="text-lg font-bold text-slate-900">{previewDoc.original_filename}</h3>
                <p className="text-xs text-slate-500">
                  {previewDoc.category} • {previewDoc.page_count} page(s) • {previewDoc.chunks_count} semantic chunks
                </p>
              </div>
              <button
                onClick={() => {
                  setPreviewDoc(null);
                  if (previewUrl) URL.revokeObjectURL(previewUrl);
                }}
                className="p-2 rounded-xl hover:bg-slate-100 text-slate-500"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="px-6 pt-3 border-b border-slate-200 flex gap-2">
              {[
                { id: "extracted", label: "Extracted Pages & Tables" },
                { id: "metadata", label: "Metadata & Entities" },
                ...(previewUrl ? [{ id: "file", label: "Original File Preview" }] : []),
              ].map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => setPreviewTab(tab.id as any)}
                  className={`px-4 py-2 text-xs font-semibold border-b-2 transition-colors ${
                    previewTab === tab.id
                      ? "border-blue-600 text-blue-600"
                      : "border-transparent text-slate-500 hover:text-slate-800"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            <div className="flex-1 overflow-y-auto p-6 space-y-4">
              {previewTab === "extracted" &&
                previewDoc.pages.map((p) => (
                  <div key={p.page_number} className="p-4 rounded-2xl border border-slate-200 bg-slate-50/60">
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-xs font-bold uppercase tracking-wider text-blue-700">
                        Page {p.page_number} — {p.section_title}
                      </span>
                      <div className="flex items-center gap-2 text-[11px]">
                        {p.is_scanned && (
                          <span className="px-2 py-0.5 rounded bg-violet-100 text-violet-700 font-semibold">
                            OCR Applied ({p.ocr_confidence ? `${Math.round(p.ocr_confidence * 100)}%` : "Done"})
                          </span>
                        )}
                        <span className="text-slate-500">{p.word_count} words</span>
                      </div>
                    </div>
                    <pre className="whitespace-pre-wrap text-xs text-slate-700 font-sans leading-relaxed">
                      {p.combined_text || "No text extracted on this page."}
                    </pre>
                    {p.tables_json?.length > 0 && (
                      <div className="mt-3 space-y-2">
                        {p.tables_json.map((tbl) => (
                          <div key={tbl.table_index} className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
                            <div className="px-3 py-1.5 bg-slate-100 text-[11px] font-bold text-slate-700 flex items-center gap-1.5">
                              <Table2 className="w-3.5 h-3.5" />
                              Table {tbl.table_index} {tbl.sheet_name ? `(${tbl.sheet_name})` : ""}
                            </div>
                            <table className="w-full text-xs">
                              <tbody>
                                {tbl.rows.slice(0, 15).map((r, rIdx) => (
                                  <tr key={rIdx} className={rIdx === 0 ? "bg-slate-50 font-semibold" : "border-t border-slate-100"}>
                                    {r.map((cell, cIdx) => (
                                      <td key={cIdx} className="px-2.5 py-1.5 text-slate-700">
                                        {cell}
                                      </td>
                                    ))}
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                ))}

              {previewTab === "metadata" && previewDoc.metadata_record && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                  <div className="p-4 rounded-2xl border border-slate-200 bg-slate-50/70 space-y-2">
                    <p><strong>Title:</strong> {previewDoc.metadata_record.title}</p>
                    <p><strong>Author:</strong> {previewDoc.metadata_record.author}</p>
                    <p><strong>Organization:</strong> {previewDoc.metadata_record.organization}</p>
                    <p><strong>Document Date:</strong> {previewDoc.metadata_record.document_date}</p>
                    <p><strong>Type:</strong> {previewDoc.metadata_record.document_type}</p>
                  </div>
                  <div className="p-4 rounded-2xl border border-slate-200 bg-slate-50/70 space-y-2">
                    <p><strong>Parties Involved:</strong> {previewDoc.metadata_record.parties_involved.join(", ") || "Not Found"}</p>
                    <p><strong>Financial Amounts:</strong> {previewDoc.metadata_record.financial_amounts.join(", ") || "Not Found"}</p>
                    <p><strong>Contract Dates:</strong> {previewDoc.metadata_record.contract_dates.join("; ") || "Not Found"}</p>
                  </div>
                </div>
              )}

              {previewTab === "file" && previewUrl && (
                <div className="h-[65vh] rounded-2xl overflow-hidden border border-slate-200">
                  {previewDoc.file_type === "pdf" ? (
                    <iframe src={previewUrl} className="w-full h-full" title="PDF Preview" />
                  ) : (
                    <img src={previewUrl} alt={previewDoc.original_filename} className="max-h-full mx-auto object-contain" />
                  )}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
