import React, { useState } from "react";
import {
  ArrowRight,
  CheckCircle2,
  Eye,
  EyeOff,
  FileSearch,
  Lock,
  Mail,
  Scale,
  ShieldCheck,
  Sparkles,
  User as UserIcon,
  Building2,
} from "lucide-react";
import { useAuth } from "../hooks/useAuth";

export const LoginPage: React.FC = () => {
  const { login, register } = useAuth();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [organization, setOrganization] = useState("Enterprise Workspace");
  const [showPass, setShowPass] = useState(false);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      if (mode === "login") {
        await login(email.trim(), password);
      } else {
        await register({
          email: email.trim(),
          password,
          full_name: fullName.trim(),
          organization: organization.trim() || "Enterprise Workspace",
        });
      }
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Authentication failed. Please verify your credentials.");
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = () => {
    setMode("login");
    setEmail("analyst@docusphere.ai");
    setPassword("DocuSphere@2026");
    setError("");
  };

  return (
    <div className="min-h-screen bg-navy-950 flex flex-col lg:flex-row">
      {/* Left Brand / Capability Panel */}
      <div className="lg:w-[54%] relative overflow-hidden p-8 lg:p-14 flex flex-col justify-between bg-gradient-to-br from-navy-900 via-navy-950 to-slate-950 text-white border-b lg:border-b-0 lg:border-r border-slate-800/80">
        <div className="absolute -top-28 -left-28 w-96 h-96 rounded-full bg-blue-600/20 blur-3xl pointer-events-none" />
        <div className="absolute bottom-0 right-0 w-96 h-96 rounded-full bg-violet-600/20 blur-3xl pointer-events-none" />

        <div className="relative z-10 flex items-center gap-3">
          <div className="w-11 h-11 rounded-2xl bg-gradient-to-br from-blue-500 to-violet-600 flex items-center justify-center shadow-lg shadow-blue-600/30">
            <Sparkles className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-extrabold tracking-tight">DocuSphere AI</h1>
            <p className="text-xs text-slate-400 font-medium tracking-wide uppercase">
              Multimodal Generative AI Document Intelligence
            </p>
          </div>
        </div>

        <div className="relative z-10 my-10 lg:my-0 max-w-xl">
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-blue-500/10 border border-blue-400/25 text-blue-300 text-xs font-semibold mb-5">
            <ShieldCheck className="w-4 h-4" />
            Source-Grounded Enterprise Intelligence • Zero Fabrication
          </div>
          <h2 className="text-3xl lg:text-4xl font-extrabold leading-tight tracking-tight">
            Read, Reason, Compare &amp; Audit Complex Documents at Enterprise Scale.
          </h2>
          <p className="mt-4 text-slate-300 text-sm lg:text-base leading-relaxed">
            Built for legal, finance, and operations teams. Process native PDFs, scanned documents with OCR,
            DOCX contracts, XLSX workbooks, and images with page-level citations and 3-version agreement diffing.
          </p>

          <div className="mt-8 grid grid-cols-1 sm:grid-cols-2 gap-4">
            {[
              {
                icon: <FileSearch className="w-4 h-4 text-blue-400" />,
                title: "Multimodal OCR & Tables",
                desc: "PyMuPDF, DOCX, XLSX & ONNX OCR extraction",
              },
              {
                icon: <Scale className="w-4 h-4 text-violet-400" />,
                title: "3-Version Contract AI",
                desc: "Clause diffs, omissions & contradiction detection",
              },
              {
                icon: <CheckCircle2 className="w-4 h-4 text-emerald-400" />,
                title: "Strict Citation Grounding",
                desc: "Refuses unsupported answers automatically",
              },
              {
                icon: <ShieldCheck className="w-4 h-4 text-cyan-400" />,
                title: "Evaluation Center",
                desc: "Measured retrieval, citation & hallucination rates",
              },
            ].map((item) => (
              <div
                key={item.title}
                className="p-4 rounded-2xl bg-white/[0.04] border border-white/10 backdrop-blur-sm"
              >
                <div className="flex items-center gap-2 font-semibold text-sm text-white">
                  {item.icon}
                  {item.title}
                </div>
                <p className="mt-1 text-xs text-slate-400">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="relative z-10 text-xs text-slate-500 flex flex-wrap items-center justify-between gap-2">
          <span>Enterprise Document Workspace • Encrypted JWT Sessions</span>
          <span>SQLite / PostgreSQL Ready Architecture</span>
        </div>
      </div>

      {/* Right Auth Form Panel */}
      <div className="flex-1 flex items-center justify-center p-6 sm:p-12 bg-slate-50">
        <div className="w-full max-w-md bg-white rounded-3xl shadow-xl shadow-slate-200/70 border border-slate-200/80 p-8">
          <div className="flex rounded-xl bg-slate-100 p-1 mb-6">
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setError("");
              }}
              className={`flex-1 py-2 text-sm font-semibold rounded-lg transition-all ${
                mode === "login" ? "bg-white text-slate-900 shadow-sm" : "text-slate-500 hover:text-slate-800"
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setError("");
              }}
              className={`flex-1 py-2 text-sm font-semibold rounded-lg transition-all ${
                mode === "register" ? "bg-white text-slate-900 shadow-sm" : "text-slate-500 hover:text-slate-800"
              }`}
            >
              Create Account
            </button>
          </div>

          <h3 className="text-2xl font-bold text-slate-900">
            {mode === "login" ? "Welcome back" : "Create workspace account"}
          </h3>
          <p className="mt-1 text-sm text-slate-500">
            {mode === "login"
              ? "Sign in to access your documents, RAG chat, and contract reports."
              : "Register an isolated enterprise workspace for your documents."}
          </p>

          {error && (
            <div className="mt-4 p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs font-medium text-rose-700">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            {mode === "register" && (
              <>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1.5">Full Name</label>
                  <div className="relative">
                    <UserIcon className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                    <input
                      type="text"
                      required
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      placeholder="Dr. Ananya Rao"
                      className="w-full pl-10 pr-4 py-2.5 text-sm border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-500"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1.5">Organization</label>
                  <div className="relative">
                    <Building2 className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                    <input
                      type="text"
                      value={organization}
                      onChange={(e) => setOrganization(e.target.value)}
                      placeholder="Apex Legal & Finance"
                      className="w-full pl-10 pr-4 py-2.5 text-sm border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-500"
                    />
                  </div>
                </div>
              </>
            )}

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">Work Email</label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="analyst@docusphere.ai"
                  className="w-full pl-10 pr-4 py-2.5 text-sm border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-500"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">Password</label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type={showPass ? "text" : "password"}
                  required
                  minLength={6}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full pl-10 pr-10 py-2.5 text-sm border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-500"
                />
                <button
                  type="button"
                  onClick={() => setShowPass(!showPass)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700"
                >
                  {showPass ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-2.5 px-4 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 hover:from-blue-700 hover:to-violet-700 text-white font-semibold text-sm shadow-lg shadow-blue-600/20 flex items-center justify-center gap-2 transition-all disabled:opacity-60"
            >
              {submitting ? "Authenticating..." : mode === "login" ? "Sign In to Workspace" : "Create Account"}
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>

          {/* Pre-seeded Demo Account Helper */}
          <div className="mt-6 pt-5 border-t border-slate-100">
            <div className="flex items-center justify-between gap-3 p-3.5 rounded-2xl bg-slate-50 border border-slate-200/80">
              <div>
                <p className="text-xs font-bold text-slate-800">Pre-seeded Analyst Account</p>
                <p className="text-[11px] text-slate-500 mt-0.5">
                  <code className="text-blue-700">analyst@docusphere.ai</code> /{" "}
                  <code className="text-blue-700">DocuSphere@2026</code>
                </p>
              </div>
              <button
                type="button"
                onClick={fillDemo}
                className="px-3 py-1.5 rounded-lg bg-white border border-slate-200 text-xs font-semibold text-blue-600 hover:bg-blue-50 shrink-0"
              >
                Use Demo
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
