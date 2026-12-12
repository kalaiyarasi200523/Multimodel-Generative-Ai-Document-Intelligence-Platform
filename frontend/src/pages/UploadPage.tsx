import React, { useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  FileUp,
  Loader2,
  RefreshCw,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { documentsApi } from "../services/api";
import { ProcessingJob } from "../types";
import { Card, StatusPill, formatBytes } from "../components/UI";

const ALLOWED_EXTS = ["pdf", "docx", "xlsx", "png", "jpg", "jpeg", "tiff"];
const MAX_MB = 50;

const PIPELINE_STAGES = [
  "File received",
  "Document validation",
  "Text extraction",
  "OCR processing",
  "Table extraction",
  "Document classification",
  "Semantic chunking",
  "Embedding generation",
  "Vector database storage",
  "Processing completed",
];

export const UploadPage: React.FC<{ onCompleted?: () => void }> = ({ onCompleted }) => {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [dragOver, setDragOver] = useState(false);
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [validationError, setValidationError] = useState("");
  const [uploading, setUploading] = useState(false);
  const [uploadPct, setUploadPct] = useState(0);
  const [jobs, setJobs] = useState<ProcessingJob[]>([]);
  const [docNames, setDocNames] = useState<Record<number, string>>({});

  const loadJobsAndDocs = async () => {
    try {
      const [jobsRes, docsRes] = await Promise.all([documentsApi.jobs(20), documentsApi.list()]);
      setJobs(jobsRes.data || []);
      const nameMap: Record<number, string> = {};
      (docsRes.data || []).forEach((d: any) => {
        nameMap[d.id] = d.original_filename;
      });
      setDocNames(nameMap);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadJobsAndDocs();
    const timer = setInterval(loadJobsAndDocs, 2000);
    return () => clearInterval(timer);
  }, []);

  const addFiles = (incoming: FileList | File[]) => {
    setValidationError("");
    const valid: File[] = [];
    const errors: string[] = [];
    Array.from(incoming).forEach((file) => {
      const ext = file.name.split(".").pop()?.toLowerCase() || "";
      if (!ALLOWED_EXTS.includes(ext)) {
        errors.push(`${file.name}: unsupported extension .${ext}`);
        return;
      }
      if (file.size > MAX_MB * 1024 * 1024) {
        errors.push(`${file.name}: exceeds ${MAX_MB} MB limit`);
        return;
      }
      if (file.size === 0) {
        errors.push(`${file.name}: file is empty`);
        return;
      }
      valid.push(file);
    });
    if (errors.length) setValidationError(errors.join(" • "));
    if (valid.length) {
      setSelectedFiles((prev) => [...prev, ...valid]);
    }
  };

  const handleUpload = async () => {
    if (!selectedFiles.length) return;
    setUploading(true);
    setUploadPct(0);
    setValidationError("");
    try {
      const res = await documentsApi.upload(selectedFiles, setUploadPct);
      const uploadedDocs = res.data?.documents || [];
      const newNames = { ...docNames };
      uploadedDocs.forEach((d: any) => {
        newNames[d.id] = d.original_filename;
      });
      setDocNames(newNames);
      setSelectedFiles([]);
      await loadJobsAndDocs();
      onCompleted?.();
    } catch (err: any) {
      setValidationError(err?.response?.data?.detail || "Upload failed. Check file validity and server logs.");
    } finally {
      setUploading(false);
    }
  };

  const handleRetry = async (docId: number) => {
    try {
      await documentsApi.reprocess(docId);
      await loadJobsAndDocs();
    } catch (err: any) {
      setValidationError(err?.response?.data?.detail || "Failed to retry processing.");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900">Upload &amp; Multimodal Processing Pipeline</h1>
        <p className="text-sm text-slate-500 mt-1">
          Supports PDF (text &amp; scanned), DOCX, XLSX, PNG, JPG, JPEG, and TIFF up to {MAX_MB} MB per file.
        </p>
      </div>

      {/* Dropzone Card */}
      <Card className="p-6">
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragOver(false);
            if (e.dataTransfer.files) addFiles(e.dataTransfer.files);
          }}
          onClick={() => fileInputRef.current?.click()}
          className={`cursor-pointer rounded-2xl border-2 border-dashed p-10 text-center transition-all ${
            dragOver
              ? "border-blue-500 bg-blue-50/70"
              : "border-slate-300 hover:border-blue-400 hover:bg-slate-50/80"
          }`}
        >
          <input
            ref={fileInputRef}
            type="file"
            multiple
            accept=".pdf,.docx,.xlsx,.png,.jpg,.jpeg,.tiff"
            className="hidden"
            onChange={(e) => {
              if (e.target.files) addFiles(e.target.files);
              e.target.value = "";
            }}
          />
          <div className="mx-auto w-14 h-14 rounded-2xl bg-gradient-to-br from-blue-600 to-violet-600 text-white flex items-center justify-center shadow-lg shadow-blue-600/20 mb-4">
            <UploadCloud className="w-7 h-7" />
          </div>
          <p className="text-base font-bold text-slate-900">
            Drag &amp; drop documents here, or click to browse
          </p>
          <p className="text-xs text-slate-500 mt-1.5">
            Automatic scanned-page OCR, table extraction, classification, semantic chunking, and vector indexing
          </p>
        </div>

        {validationError && (
          <div className="mt-4 p-3.5 rounded-xl bg-rose-50 border border-rose-200 flex items-center gap-2 text-xs font-medium text-rose-700">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{validationError}</span>
          </div>
        )}

        {selectedFiles.length > 0 && (
          <div className="mt-5 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                Staged Files ({selectedFiles.length})
              </span>
              <button
                onClick={handleUpload}
                disabled={uploading}
                className="px-4 py-2 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 hover:from-blue-700 hover:to-violet-700 text-white text-xs font-semibold flex items-center gap-2 shadow-md disabled:opacity-60"
              >
                {uploading ? <Loader2 className="w-4 h-4 animate-spin" /> : <FileUp className="w-4 h-4" />}
                {uploading ? `Uploading ${uploadPct}%...` : "Upload & Start Pipeline"}
              </button>
            </div>
            {uploading && (
              <div className="w-full h-2 rounded-full bg-slate-100 overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-blue-600 to-violet-600 transition-all"
                  style={{ width: `${uploadPct}%` }}
                />
              </div>
            )}
            <div className="divide-y divide-slate-100 border border-slate-200 rounded-xl overflow-hidden">
              {selectedFiles.map((f, idx) => (
                <div key={`${f.name}-${idx}`} className="px-4 py-2.5 flex items-center justify-between bg-white text-sm">
                  <div className="flex items-center gap-3 min-w-0">
                    <span className="px-2 py-0.5 rounded bg-slate-100 text-[11px] font-bold uppercase text-slate-600">
                      {f.name.split(".").pop()}
                    </span>
                    <span className="font-medium text-slate-800 truncate">{f.name}</span>
                    <span className="text-xs text-slate-400">{formatBytes(f.size)}</span>
                  </div>
                  <button
                    onClick={() => setSelectedFiles((prev) => prev.filter((_, i) => i !== idx))}
                    className="text-slate-400 hover:text-rose-600 p-1"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}
      </Card>

      {/* Live 10-Stage Processing Jobs */}
      <Card className="p-6">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-base font-bold text-slate-900">Real-Time Processing Jobs</h2>
            <p className="text-xs text-slate-500">Live 10-stage backend execution status and logs</p>
          </div>
          <button
            onClick={loadJobsAndDocs}
            className="px-3 py-1.5 rounded-xl border border-slate-200 text-xs font-semibold text-slate-600 hover:bg-slate-50 flex items-center gap-1.5"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh
          </button>
        </div>

        {jobs.length === 0 ? (
          <p className="text-sm text-slate-500 py-8 text-center">No processing jobs yet. Upload files above to begin.</p>
        ) : (
          <div className="space-y-4">
            {jobs.map((job) => (
              <div key={job.job_uid} className="p-4 rounded-2xl border border-slate-200 bg-slate-50/60">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2.5">
                    <span className="text-sm font-bold text-slate-900">
                      {docNames[job.document_id] || `Document #${job.document_id}`}
                    </span>
                    <StatusPill status={job.status} />
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="text-xs font-semibold text-slate-600">
                      {job.current_stage} ({job.progress}%)
                    </span>
                    {job.status === "failed" && (
                      <button
                        onClick={() => handleRetry(job.document_id)}
                        className="px-2.5 py-1 rounded-lg bg-rose-600 text-white text-xs font-semibold hover:bg-rose-700 flex items-center gap-1"
                      >
                        <RefreshCw className="w-3 h-3" />
                        Retry
                      </button>
                    )}
                  </div>
                </div>

                <div className="mt-3 w-full h-2 rounded-full bg-slate-200 overflow-hidden">
                  <div
                    className={`h-full transition-all duration-300 ${
                      job.status === "failed"
                        ? "bg-rose-500"
                        : job.status === "completed"
                        ? "bg-emerald-500"
                        : "bg-gradient-to-r from-blue-600 to-violet-600"
                    }`}
                    style={{ width: `${job.progress}%` }}
                  />
                </div>

                {/* 10-stage stepper */}
                <div className="mt-3 grid grid-cols-2 sm:grid-cols-5 gap-1.5">
                  {PIPELINE_STAGES.map((stage, idx) => {
                    const threshold = (idx + 1) * 10;
                    const done =
                      job.status === "completed" ||
                      job.stages_log?.some((l) => l.stage === stage) ||
                      job.progress >= threshold;
                    const current = job.current_stage === stage && job.status === "processing";
                    return (
                      <div
                        key={stage}
                        className={`px-2 py-1 rounded-lg text-[11px] font-medium flex items-center gap-1.5 border ${
                          current
                            ? "bg-blue-50 border-blue-200 text-blue-700"
                            : done
                            ? "bg-emerald-50/70 border-emerald-200/70 text-emerald-700"
                            : "bg-white border-slate-200/70 text-slate-400"
                        }`}
                      >
                        {done && !current ? (
                          <CheckCircle2 className="w-3 h-3 shrink-0" />
                        ) : current ? (
                          <Loader2 className="w-3 h-3 animate-spin shrink-0" />
                        ) : (
                          <span className="w-2 h-2 rounded-full bg-slate-300 shrink-0" />
                        )}
                        <span className="truncate">{stage}</span>
                      </div>
                    );
                  })}
                </div>

                {job.error_message && (
                  <p className="mt-2.5 text-xs font-medium text-rose-600 bg-rose-50 p-2 rounded-lg border border-rose-200">
                    Error: {job.error_message}
                  </p>
                )}
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
};
