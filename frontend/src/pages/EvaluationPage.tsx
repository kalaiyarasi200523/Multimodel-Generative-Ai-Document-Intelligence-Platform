import React, { useEffect, useState } from "react";
import {
  CheckCircle2,
  FileCheck2,
  Loader2,
  Play,
  Plus,
  ShieldCheck,
  Sparkles,
  Trash2,
} from "lucide-react";
import { analyticsApi, documentsApi } from "../services/api";
import { DocumentItem, EvaluationResult } from "../types";
import { Card, EmptyState, ModeBadge } from "../components/UI";

interface TestCaseForm {
  question: string;
  expected_keywords: string;
  expected_document_id: number | "";
  expected_page_number: string;
  should_be_unanswerable: boolean;
}

export const EvaluationPage: React.FC = () => {
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [results, setResults] = useState<EvaluationResult[]>([]);
  const [activeResult, setActiveResult] = useState<EvaluationResult | null>(null);
  const [runName, setRunName] = useState("Enterprise RAG & Hallucination Benchmark");
  const [cases, setCases] = useState<TestCaseForm[]>([]);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([documentsApi.list({ status: "completed" }), analyticsApi.evaluationResults()]).then(([dRes, eRes]) => {
      setDocs(dRes.data || []);
      const list: EvaluationResult[] = eRes.data || [];
      setResults(list);
      if (list.length > 0) setActiveResult(list[0]);
    });
  }, []);

  const loadSampleCases = async () => {
    setError("");
    const res = await analyticsApi.sampleEvalCases();
    const rawCases = res.data?.test_cases || [];
    if (!rawCases.length) {
      setError(res.data?.message || "Upload and process at least one document first.");
      return;
    }
    setCases(
      rawCases.map((c: any) => ({
        question: c.question,
        expected_keywords: (c.expected_keywords || []).join(", "),
        expected_document_id: c.expected_document_id || "",
        expected_page_number: c.expected_page_number ? String(c.expected_page_number) : "",
        should_be_unanswerable: Boolean(c.should_be_unanswerable),
      }))
    );
  };

  const addEmptyCase = () => {
    setCases((prev) => [
      ...prev,
      {
        question: "",
        expected_keywords: "",
        expected_document_id: "",
        expected_page_number: "",
        should_be_unanswerable: false,
      },
    ]);
  };

  const handleRunEval = async () => {
    setError("");
    setRunning(true);
    try {
      const payloadCases = cases
        .filter((c) => c.question.trim().length >= 3)
        .map((c) => ({
          question: c.question.trim(),
          expected_keywords: c.expected_keywords
            .split(",")
            .map((s) => s.trim())
            .filter(Boolean),
          expected_document_id: c.expected_document_id ? Number(c.expected_document_id) : null,
          expected_page_number: c.expected_page_number ? Number(c.expected_page_number) : null,
          should_be_unanswerable: c.should_be_unanswerable,
        }));

      const res = await analyticsApi.runEvaluation({
        run_name: runName.trim() || "RAG Evaluation Run",
        test_cases: payloadCases,
        auto_generate_from_docs: payloadCases.length === 0,
      });
      setActiveResult(res.data);
      setResults((prev) => [res.data, ...prev]);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Evaluation failed.");
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">Evaluation Center</h1>
          <p className="text-sm text-slate-500 mt-1">
            Measure real answer correctness, retrieval relevance, citation accuracy, evidence coverage, and hallucination refusal rate.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={loadSampleCases}
            disabled={docs.length === 0}
            className="px-3.5 py-2 rounded-xl border border-slate-200 bg-white text-xs font-semibold text-slate-700 hover:bg-slate-50 flex items-center gap-1.5 disabled:opacity-50"
          >
            <Sparkles className="w-3.5 h-3.5 text-violet-600" />
            Generate Grounded Test Cases
          </button>
          <button
            onClick={handleRunEval}
            disabled={running || docs.length === 0}
            className="px-4 py-2 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 text-white text-xs font-semibold flex items-center gap-2 shadow-md disabled:opacity-50"
          >
            {running ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
            Run Evaluation
          </button>
        </div>
      </div>

      {/* Test Case Builder */}
      <Card className="p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <input
            type="text"
            value={runName}
            onChange={(e) => setRunName(e.target.value)}
            className="px-3.5 py-2 text-sm font-semibold border border-slate-200 rounded-xl w-full sm:w-96"
            placeholder="Evaluation run name..."
          />
          <button
            onClick={addEmptyCase}
            className="px-3 py-1.5 rounded-xl bg-slate-100 hover:bg-slate-200 text-xs font-semibold text-slate-700 flex items-center gap-1"
          >
            <Plus className="w-3.5 h-3.5" />
            Add Test Question
          </button>
        </div>

        {error && <p className="text-xs font-medium text-rose-600">{error}</p>}

        {cases.length === 0 ? (
          <p className="text-xs text-slate-500">
            Click <strong>Generate Grounded Test Cases</strong> to derive verifiable questions from your uploaded documents (including an unanswerable hallucination probe), or click <strong>Run Evaluation</strong> to auto-generate and run immediately.
          </p>
        ) : (
          <div className="space-y-3">
            {cases.map((tc, idx) => (
              <div key={idx} className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 grid grid-cols-1 md:grid-cols-12 gap-2.5 items-center text-xs">
                <input
                  type="text"
                  value={tc.question}
                  onChange={(e) => {
                    const next = [...cases];
                    next[idx].question = e.target.value;
                    setCases(next);
                  }}
                  placeholder="Evaluation question..."
                  className="md:col-span-5 px-3 py-2 rounded-lg border border-slate-200 bg-white"
                />
                <input
                  type="text"
                  value={tc.expected_keywords}
                  onChange={(e) => {
                    const next = [...cases];
                    next[idx].expected_keywords = e.target.value;
                    setCases(next);
                  }}
                  placeholder="Expected keywords (comma-separated)"
                  disabled={tc.should_be_unanswerable}
                  className="md:col-span-3 px-3 py-2 rounded-lg border border-slate-200 bg-white disabled:bg-slate-100"
                />
                <select
                  value={tc.expected_document_id}
                  onChange={(e) => {
                    const next = [...cases];
                    next[idx].expected_document_id = e.target.value ? Number(e.target.value) : "";
                    setCases(next);
                  }}
                  disabled={tc.should_be_unanswerable}
                  className="md:col-span-2 px-2 py-2 rounded-lg border border-slate-200 bg-white disabled:bg-slate-100"
                >
                  <option value="">Any Doc</option>
                  {docs.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.original_filename}
                    </option>
                  ))}
                </select>
                <label className="md:col-span-1 flex items-center gap-1 font-medium text-slate-700">
                  <input
                    type="checkbox"
                    checked={tc.should_be_unanswerable}
                    onChange={(e) => {
                      const next = [...cases];
                      next[idx].should_be_unanswerable = e.target.checked;
                      setCases(next);
                    }}
                  />
                  Refuse
                </label>
                <button
                  onClick={() => setCases(cases.filter((_, i) => i !== idx))}
                  className="md:col-span-1 text-slate-400 hover:text-rose-600 justify-self-end"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        )}
      </Card>

      {/* Measured Evaluation Results */}
      {!activeResult ? (
        <EmptyState
          icon={<FileCheck2 className="w-7 h-7" />}
          title="Pending Evaluation — No Test Runs Recorded Yet"
          description="We never fabricate accuracy numbers. Run an evaluation suite against your uploaded documents to measure real RAG & citation metrics."
        />
      ) : (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold text-slate-900">
                Measured Report: {activeResult.run_name}
              </h2>
              <p className="text-xs text-slate-500">
                Executed {new Date(activeResult.created_at).toLocaleString()} • {activeResult.total_questions} question(s) • Avg Latency {activeResult.avg_latency_ms} ms
              </p>
            </div>
            <ModeBadge mode={activeResult.generation_mode} />
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
            {[
              { label: "Answer Correctness", val: `${activeResult.answer_correctness}%`, cls: "text-blue-600" },
              { label: "Retrieval Relevance", val: `${activeResult.retrieval_relevance}%`, cls: "text-violet-600" },
              { label: "Citation Correctness", val: `${activeResult.citation_correctness}%`, cls: "text-emerald-600" },
              { label: "Evidence Coverage", val: `${activeResult.evidence_coverage}%`, cls: "text-cyan-600" },
              { label: "Unsupported Answer Rate", val: `${activeResult.unsupported_answer_rate}%`, cls: activeResult.unsupported_answer_rate === 0 ? "text-emerald-600" : "text-rose-600" },
            ].map((m) => (
              <Card key={m.label} className="p-4">
                <p className="text-[11px] font-bold uppercase text-slate-500">{m.label}</p>
                <p className={`text-2xl font-extrabold mt-1 ${m.cls}`}>{m.val}</p>
              </Card>
            ))}
          </div>

          <Card className="overflow-hidden">
            <div className="px-5 py-3.5 border-b border-slate-200 flex items-center gap-2 text-sm font-bold text-slate-900">
              <ShieldCheck className="w-4 h-4 text-emerald-600" />
              Per-Question Measured Trace
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-bold uppercase text-slate-500">
                    <th className="px-4 py-3">Question</th>
                    <th className="px-4 py-3">Answer Preview</th>
                    <th className="px-4 py-3">Correctness</th>
                    <th className="px-4 py-3">Retrieval</th>
                    <th className="px-4 py-3">Citation</th>
                    <th className="px-4 py-3">Hallucination</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {activeResult.question_results.map((qr, i) => (
                    <tr key={i} className="align-top">
                      <td className="px-4 py-3 font-semibold text-slate-900 min-w-[220px]">
                        {qr.question}
                        {qr.should_be_unanswerable && (
                          <span className="ml-1.5 px-1.5 py-0.5 rounded bg-amber-100 text-amber-800 text-[10px]">
                            Unanswerable Probe
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3 text-slate-600 min-w-[260px]">{qr.answer_preview}</td>
                      <td className="px-4 py-3 font-bold">{Math.round(qr.answer_correctness * 100)}%</td>
                      <td className="px-4 py-3 font-bold">{Math.round(qr.retrieval_relevance * 100)}%</td>
                      <td className="px-4 py-3 font-bold">{Math.round(qr.citation_correctness * 100)}%</td>
                      <td className="px-4 py-3">
                        {qr.unsupported_hallucination ? (
                          <span className="text-rose-600 font-bold">Unsupported</span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-emerald-700 font-semibold">
                            <CheckCircle2 className="w-3.5 h-3.5" /> Clean
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          {results.length > 1 && (
            <Card className="p-4">
              <p className="text-xs font-bold uppercase text-slate-500 mb-2">Previous Evaluation Runs</p>
              <div className="flex flex-wrap gap-2">
                {results.map((r) => (
                  <button
                    key={r.id}
                    onClick={() => setActiveResult(r)}
                    className={`px-3 py-1.5 rounded-xl text-xs font-semibold border ${
                      activeResult.id === r.id
                        ? "bg-blue-50 border-blue-300 text-blue-700"
                        : "bg-white border-slate-200 text-slate-600"
                    }`}
                  >
                    {r.run_name} ({r.answer_correctness}%)
                  </button>
                ))}
              </div>
            </Card>
          )}
        </div>
      )}
    </div>
  );
};
