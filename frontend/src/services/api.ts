import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("docusphere_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error?.response?.status === 401 && !error.config?.url?.includes("/api/auth/")) {
      localStorage.removeItem("docusphere_token");
      localStorage.removeItem("docusphere_user");
      window.dispatchEvent(new Event("docusphere:unauthorized"));
    }
    return Promise.reject(error);
  }
);

export const authApi = {
  login: (email: string, password: string) => api.post("/api/auth/login", { email, password }),
  register: (payload: { email: string; password: string; full_name: string; organization: string }) =>
    api.post("/api/auth/register", payload),
  me: () => api.get("/api/auth/me"),
};

export const documentsApi = {
  upload: (files: File[], onProgress?: (pct: number) => void) => {
    const form = new FormData();
    files.forEach((f) => form.append("files", f));
    return api.post("/api/documents/upload", form, {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress: (evt) => {
        if (onProgress && evt.total) {
          onProgress(Math.round((evt.loaded * 100) / evt.total));
        }
      },
    });
  },
  list: (params?: { q?: string; category?: string; file_type?: string; status?: string }) =>
    api.get("/api/documents", { params }),
  detail: (id: number) => api.get(`/api/documents/${id}`),
  reprocess: (id: number) => api.post(`/api/documents/${id}/reprocess`),
  delete: (id: number) => api.delete(`/api/documents/${id}`),
  downloadBlob: (id: number) => api.get(`/api/documents/${id}/download`, { responseType: "blob" }),
  previewBlob: (id: number) => api.get(`/api/documents/${id}/preview`, { responseType: "blob" }),
  jobs: (limit = 25) => api.get("/api/documents/jobs", { params: { limit } }),
  jobStatus: (jobUid: string) => api.get(`/api/documents/jobs/${jobUid}`),
};

export const chatApi = {
  listSessions: () => api.get("/api/chat/sessions"),
  createSession: (title: string) => api.post("/api/chat/sessions", null, { params: { title } }),
  deleteSession: (id: number) => api.delete(`/api/chat/sessions/${id}`),
  ask: (payload: { session_id?: number; question: string; document_ids?: number[]; top_k?: number }) =>
    api.post("/api/chat/ask", payload),
};

export const analysisApi = {
  summarize: (docId: number, max_sentences = 6) => api.post(`/api/analysis/${docId}/summarize`, { max_sentences }),
  extract: (docId: number) => api.get(`/api/analysis/${docId}/extract`),
  classify: (docId: number) => api.post(`/api/analysis/${docId}/classify`),
  compare: (document_ids: number[], title?: string) => api.post("/api/analysis/compare", { document_ids, title }),
  compareHistory: () => api.get("/api/analysis/compare/history"),
  analyzeThreeContracts: (payload: {
    version1_doc_id: number;
    version2_doc_id: number;
    version3_doc_id: number;
    title?: string;
  }) => api.post("/api/analysis/contracts/analyze-three-versions", payload),
  contractHistory: () => api.get("/api/analysis/contracts/history"),
};

export const searchApi = {
  query: (payload: {
    query: string;
    mode: string;
    category?: string;
    entity?: string;
    date_from?: string;
    date_to?: string;
    document_ids?: number[];
    top_k?: number;
  }) => api.post("/api/search/query", payload),
};

export const analyticsApi = {
  dashboard: () => api.get("/api/analytics/dashboard"),
  sampleEvalCases: () => api.get("/api/analytics/evaluation/sample-cases"),
  runEvaluation: (payload: {
    run_name: string;
    document_ids?: number[];
    test_cases: Array<{
      question: string;
      expected_keywords: string[];
      expected_document_id?: number | null;
      expected_page_number?: number | null;
      should_be_unanswerable: boolean;
    }>;
    auto_generate_from_docs: boolean;
  }) => api.post("/api/analytics/evaluation/run", payload),
  evaluationResults: () => api.get("/api/analytics/evaluation/results"),
};

export const settingsApi = {
  getLLM: () => api.get("/api/settings/llm"),
  updateLLM: (payload: Record<string, string>) => api.put("/api/settings/llm", payload),
  health: () => api.get("/api/health"),
};
