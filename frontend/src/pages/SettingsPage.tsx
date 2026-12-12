import React, { useEffect, useState } from "react";
import { CheckCircle2, Cpu, Database, Save, ScanText, Shield } from "lucide-react";
import { settingsApi } from "../services/api";
import { LLMSettings } from "../types";
import { Card, LoadingSpinner } from "../components/UI";

export const SettingsPage: React.FC = () => {
  const [settings, setSettings] = useState<LLMSettings | null>(null);
  const [provider, setProvider] = useState("none");
  const [openaiKey, setOpenaiKey] = useState("");
  const [openaiBaseUrl, setOpenaiBaseUrl] = useState("https://api.openai.com/v1");
  const [openaiModel, setOpenaiModel] = useState("gpt-4o-mini");
  const [geminiKey, setGeminiKey] = useState("");
  const [geminiModel, setGeminiModel] = useState("gemini-2.0-flash");
  const [ollamaBaseUrl, setOllamaBaseUrl] = useState("http://localhost:11434");
  const [ollamaModel, setOllamaModel] = useState("llama3.1");
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState("");

  useEffect(() => {
    settingsApi.getLLM().then((res) => {
      const s: LLMSettings = res.data;
      setSettings(s);
      setProvider(s.llm_provider);
      setOpenaiBaseUrl(s.openai_base_url);
      setOpenaiModel(s.openai_model);
      setGeminiModel(s.gemini_model);
      setOllamaBaseUrl(s.ollama_base_url);
      setOllamaModel(s.ollama_model);
    });
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setSavedMsg("");
    try {
      const payload: Record<string, string> = {
        llm_provider: provider,
        openai_base_url: openaiBaseUrl,
        openai_model: openaiModel,
        gemini_model: geminiModel,
        ollama_base_url: ollamaBaseUrl,
        ollama_model: ollamaModel,
      };
      if (openaiKey.trim()) payload.openai_api_key = openaiKey.trim();
      if (geminiKey.trim()) payload.gemini_api_key = geminiKey.trim();

      const res = await settingsApi.updateLLM(payload);
      setSettings(res.data);
      setOpenaiKey("");
      setGeminiKey("");
      setSavedMsg("Settings saved for current server session.");
    } finally {
      setSaving(false);
    }
  };

  if (!settings) return <LoadingSpinner label="Loading platform settings..." />;

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900">Platform Settings &amp; AI Backends</h1>
        <p className="text-sm text-slate-500 mt-1">
          Configure external LLM providers (or run 100% locally with Grounded Fallback) and inspect active AI engines.
        </p>
      </div>

      {/* Active Infrastructure */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card className="p-4">
          <div className="flex items-center gap-2 text-xs font-bold uppercase text-slate-500">
            <Database className="w-4 h-4 text-blue-600" /> Vector Database
          </div>
          <p className="mt-2 text-sm font-bold text-slate-900">{settings.vector_db_backend}</p>
        </Card>
        <Card className="p-4">
          <div className="flex items-center gap-2 text-xs font-bold uppercase text-slate-500">
            <Cpu className="w-4 h-4 text-violet-600" /> Embedding Engine
          </div>
          <p className="mt-2 text-sm font-bold text-slate-900">{settings.embedding_backend}</p>
        </Card>
        <Card className="p-4">
          <div className="flex items-center gap-2 text-xs font-bold uppercase text-slate-500">
            <ScanText className="w-4 h-4 text-emerald-600" /> OCR Engine
          </div>
          <p className="mt-2 text-sm font-bold text-slate-900">{settings.ocr_backend}</p>
        </Card>
      </div>

      {/* LLM Configuration */}
      <Card className="p-6">
        <form onSubmit={handleSave} className="space-y-5">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-slate-900">Generative AI Provider</h2>
              <p className="text-xs text-slate-500">
                Secrets are never exposed in responses; API keys can also be set via backend <code>.env</code>.
              </p>
            </div>
            <Shield className="w-5 h-5 text-blue-600" />
          </div>

          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1.5">Active Provider</label>
            <select
              value={provider}
              onChange={(e) => setProvider(e.target.value)}
              className="w-full sm:w-80 px-3.5 py-2.5 text-sm border border-slate-200 rounded-xl bg-white"
            >
              <option value="none">Local Grounded Fallback (No External API Key Needed)</option>
              <option value="openai">OpenAI / OpenAI-Compatible API</option>
              <option value="gemini">Google Gemini API</option>
              <option value="ollama">Local Ollama Server</option>
            </select>
          </div>

          {provider === "openai" && (
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 p-4 rounded-2xl bg-slate-50 border border-slate-200">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  OpenAI API Key {settings.openai_configured && "(Configured)"}
                </label>
                <input
                  type="password"
                  value={openaiKey}
                  onChange={(e) => setOpenaiKey(e.target.value)}
                  placeholder={settings.openai_configured ? "•••••••• (leave blank to keep)" : "sk-..."}
                  className="w-full px-3 py-2 text-xs border border-slate-200 rounded-xl bg-white"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Model</label>
                <input
                  type="text"
                  value={openaiModel}
                  onChange={(e) => setOpenaiModel(e.target.value)}
                  className="w-full px-3 py-2 text-xs border border-slate-200 rounded-xl bg-white"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Base URL</label>
                <input
                  type="text"
                  value={openaiBaseUrl}
                  onChange={(e) => setOpenaiBaseUrl(e.target.value)}
                  className="w-full px-3 py-2 text-xs border border-slate-200 rounded-xl bg-white"
                />
              </div>
            </div>
          )}

          {provider === "gemini" && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 p-4 rounded-2xl bg-slate-50 border border-slate-200">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Gemini API Key {settings.gemini_configured && "(Configured)"}
                </label>
                <input
                  type="password"
                  value={geminiKey}
                  onChange={(e) => setGeminiKey(e.target.value)}
                  placeholder={settings.gemini_configured ? "•••••••• (leave blank to keep)" : "AIza..."}
                  className="w-full px-3 py-2 text-xs border border-slate-200 rounded-xl bg-white"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Gemini Model</label>
                <input
                  type="text"
                  value={geminiModel}
                  onChange={(e) => setGeminiModel(e.target.value)}
                  className="w-full px-3 py-2 text-xs border border-slate-200 rounded-xl bg-white"
                />
              </div>
            </div>
          )}

          {provider === "ollama" && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 p-4 rounded-2xl bg-slate-50 border border-slate-200">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Ollama Base URL</label>
                <input
                  type="text"
                  value={ollamaBaseUrl}
                  onChange={(e) => setOllamaBaseUrl(e.target.value)}
                  className="w-full px-3 py-2 text-xs border border-slate-200 rounded-xl bg-white"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Model Name</label>
                <input
                  type="text"
                  value={ollamaModel}
                  onChange={(e) => setOllamaModel(e.target.value)}
                  className="w-full px-3 py-2 text-xs border border-slate-200 rounded-xl bg-white"
                />
              </div>
            </div>
          )}

          {savedMsg && (
            <div className="flex items-center gap-2 text-xs font-semibold text-emerald-700 bg-emerald-50 border border-emerald-200 px-3 py-2 rounded-xl">
              <CheckCircle2 className="w-4 h-4" />
              {savedMsg}
            </div>
          )}

          <button
            type="submit"
            disabled={saving}
            className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 text-white text-xs font-semibold flex items-center gap-2 shadow-md"
          >
            <Save className="w-4 h-4" />
            {saving ? "Saving..." : "Save Configuration"}
          </button>
        </form>
      </Card>
    </div>
  );
};
