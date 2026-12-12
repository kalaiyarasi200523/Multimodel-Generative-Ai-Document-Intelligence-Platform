import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  BookOpen,
  FileText,
  Loader2,
  MessageSquarePlus,
  Send,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import { chatApi, documentsApi } from "../services/api";
import { ChatMessage, ChatSession, DocumentItem } from "../types";
import { Card, ModeBadge } from "../components/UI";

export const ChatPage: React.FC = () => {
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<number | null>(null);
  const [selectedDocIds, setSelectedDocIds] = useState<number[]>([]);
  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);
  const [error, setError] = useState("");

  const loadData = async () => {
    const [dRes, sRes] = await Promise.all([documentsApi.list({ status: "completed" }), chatApi.listSessions()]);
    setDocs(dRes.data || []);
    const sessList: ChatSession[] = sRes.data || [];
    setSessions(sessList);
    if (!activeSessionId && sessList.length > 0) {
      setActiveSessionId(sessList[0].id);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const activeSession = sessions.find((s) => s.id === activeSessionId) || null;
  const messages: ChatMessage[] = activeSession?.messages || [];

  const handleNewSession = async () => {
    const res = await chatApi.createSession("New Document Q&A");
    setSessions((prev) => [res.data, ...prev]);
    setActiveSessionId(res.data.id);
  };

  const handleDeleteSession = async (id: number) => {
    await chatApi.deleteSession(id);
    const remaining = sessions.filter((s) => s.id !== id);
    setSessions(remaining);
    if (activeSessionId === id) {
      setActiveSessionId(remaining[0]?.id || null);
    }
  };

  const toggleDocScope = (id: number) => {
    setSelectedDocIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  const handleAsk = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim() || asking) return;
    setError("");
    setAsking(true);
    try {
      const res = await chatApi.ask({
        session_id: activeSessionId || undefined,
        question: question.trim(),
        document_ids: selectedDocIds.length > 0 ? selectedDocIds : undefined,
        top_k: 6,
      });
      const returnedSessionId = res.data.session_id;
      setQuestion("");
      const sRes = await chatApi.listSessions();
      setSessions(sRes.data || []);
      setActiveSessionId(returnedSessionId);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to generate grounded response.");
    } finally {
      setAsking(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">AI Document Chat (RAG)</h1>
          <p className="text-sm text-slate-500">
            Ask source-grounded questions across one or multiple documents with page-level citations.
          </p>
        </div>
        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs font-semibold">
          <ShieldCheck className="w-4 h-4" />
          Hallucination Guard Active
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 min-h-[640px]">
        {/* Left: Sessions & Document Scope */}
        <Card className="lg:col-span-4 p-4 flex flex-col gap-5 max-h-[720px]">
          <div>
            <div className="flex items-center justify-between mb-2.5">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-500">Chat Sessions</span>
              <button
                onClick={handleNewSession}
                className="px-2.5 py-1 rounded-lg bg-blue-600 text-white text-xs font-semibold hover:bg-blue-700 flex items-center gap-1"
              >
                <MessageSquarePlus className="w-3.5 h-3.5" />
                New Chat
              </button>
            </div>
            <div className="space-y-1.5 max-h-48 overflow-y-auto pr-1">
              {sessions.length === 0 ? (
                <p className="text-xs text-slate-400 py-3 text-center">No chat sessions yet.</p>
              ) : (
                sessions.map((s) => (
                  <div
                    key={s.id}
                    onClick={() => setActiveSessionId(s.id)}
                    className={`group flex items-center justify-between px-3 py-2 rounded-xl cursor-pointer text-xs font-medium transition-colors ${
                      activeSessionId === s.id
                        ? "bg-blue-50 text-blue-700 border border-blue-200"
                        : "hover:bg-slate-50 text-slate-700 border border-transparent"
                    }`}
                  >
                    <span className="truncate">{s.title}</span>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        handleDeleteSession(s.id);
                      }}
                      className="opacity-0 group-hover:opacity-100 text-slate-400 hover:text-rose-600 p-0.5"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="border-t border-slate-100 pt-4 flex-1 flex flex-col min-h-0">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                Document Scope ({selectedDocIds.length === 0 ? "All Processed" : `${selectedDocIds.length} Selected`})
              </span>
              {selectedDocIds.length > 0 && (
                <button
                  onClick={() => setSelectedDocIds([])}
                  className="text-[11px] font-semibold text-blue-600 hover:underline"
                >
                  Clear
                </button>
              )}
            </div>
            <div className="space-y-1.5 overflow-y-auto flex-1 pr-1">
              {docs.length === 0 ? (
                <p className="text-xs text-slate-400 py-4 text-center">
                  No completed documents available. Upload &amp; process files first.
                </p>
              ) : (
                docs.map((d) => {
                  const checked = selectedDocIds.includes(d.id);
                  return (
                    <label
                      key={d.id}
                      className={`flex items-start gap-2.5 p-2.5 rounded-xl border cursor-pointer text-xs transition-colors ${
                        checked ? "bg-violet-50/70 border-violet-200" : "bg-white border-slate-200/80 hover:bg-slate-50"
                      }`}
                    >
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() => toggleDocScope(d.id)}
                        className="mt-0.5 rounded text-blue-600"
                      />
                      <div className="min-w-0">
                        <div className="font-semibold text-slate-800 truncate">{d.original_filename}</div>
                        <div className="text-[11px] text-slate-400">
                          {d.category} • {d.page_count} pg
                        </div>
                      </div>
                    </label>
                  );
                })
              )}
            </div>
          </div>
        </Card>

        {/* Right: Conversation & Citations */}
        <Card className="lg:col-span-8 flex flex-col max-h-[720px] overflow-hidden">
          <div className="flex-1 overflow-y-auto p-5 space-y-5">
            {messages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center py-12 px-4">
                <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-blue-600 to-violet-600 text-white flex items-center justify-center mb-3 shadow-md">
                  <BookOpen className="w-6 h-6" />
                </div>
                <h3 className="text-base font-bold text-slate-900">Ask Evidence-Grounded Questions</h3>
                <p className="text-xs text-slate-500 max-w-md mt-1">
                  Query financial figures, contract obligations, scanned invoice totals, or cross-document facts.
                  If evidence is missing, the AI explicitly declines rather than guessing.
                </p>
                <div className="mt-5 flex flex-wrap justify-center gap-2">
                  {[
                    "What are the payment terms and fees?",
                    "Summarize total revenue across segments.",
                    "What is the invoice total amount due?",
                  ].map((prompt) => (
                    <button
                      key={prompt}
                      onClick={() => setQuestion(prompt)}
                      className="px-3 py-1.5 rounded-xl bg-slate-100 hover:bg-blue-50 hover:text-blue-700 text-xs font-medium text-slate-700 border border-slate-200"
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((msg) => (
                <div
                  key={msg.id}
                  className={`flex flex-col ${msg.role === "user" ? "items-end" : "items-start"}`}
                >
                  <div
                    className={`max-w-[88%] rounded-2xl px-4 py-3 text-sm ${
                      msg.role === "user"
                        ? "bg-gradient-to-r from-blue-600 to-violet-600 text-white"
                        : "bg-slate-50 border border-slate-200 text-slate-800"
                    }`}
                  >
                    {msg.role === "assistant" && (
                      <div className="flex flex-wrap items-center gap-2 mb-2 pb-2 border-b border-slate-200/70">
                        <ModeBadge mode={msg.generation_mode} />
                        {!msg.evidence_sufficient ? (
                          <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-amber-700 bg-amber-50 px-2 py-0.5 rounded border border-amber-200">
                            <AlertTriangle className="w-3 h-3" />
                            Insufficient Evidence
                          </span>
                        ) : (
                          <span className="text-[11px] text-slate-500 font-medium">
                            Confidence: {Math.round(msg.confidence_score * 100)}% • {msg.latency_ms} ms
                          </span>
                        )}
                      </div>
                    )}
                    <div className="whitespace-pre-wrap leading-relaxed">{msg.content}</div>

                    {/* Citations */}
                    {msg.role === "assistant" && msg.citations && msg.citations.length > 0 && (
                      <div className="mt-3 pt-3 border-t border-slate-200/80 space-y-2">
                        <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
                          Source Evidence ({msg.citations.length})
                        </p>
                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                          {msg.citations.map((cit, i) => (
                            <div
                              key={`${cit.chunk_id}-${i}`}
                              className="p-2.5 rounded-xl bg-white border border-slate-200 text-xs"
                            >
                              <div className="flex items-center justify-between gap-1 font-semibold text-blue-700">
                                <span className="flex items-center gap-1 truncate">
                                  <FileText className="w-3 h-3 shrink-0" />
                                  {cit.document_name}
                                </span>
                                <span className="px-1.5 py-0.5 rounded bg-blue-50 text-[10px] shrink-0">
                                  Page {cit.page_number}
                                </span>
                              </div>
                              <p className="text-[10px] font-medium text-violet-700 mt-0.5 truncate">
                                {cit.section_title} • Score {cit.score}
                              </p>
                              <p className="text-[11px] text-slate-600 mt-1 line-clamp-3">{cit.excerpt}</p>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>

          {error && (
            <div className="mx-5 mb-2 p-2.5 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700">
              {error}
            </div>
          )}

          <form onSubmit={handleAsk} className="p-4 border-t border-slate-200 bg-white flex items-center gap-3">
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder={
                docs.length === 0
                  ? "Upload and process documents first..."
                  : "Ask a question about the selected documents..."
              }
              disabled={asking}
              className="flex-1 px-4 py-2.5 text-sm border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500/30"
            />
            <button
              type="submit"
              disabled={asking || !question.trim()}
              className="px-4 py-2.5 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 hover:from-blue-700 hover:to-violet-700 text-white text-sm font-semibold flex items-center gap-2 disabled:opacity-50 shadow-md"
            >
              {asking ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
              Ask AI
            </button>
          </form>
        </Card>
      </div>
    </div>
  );
};
