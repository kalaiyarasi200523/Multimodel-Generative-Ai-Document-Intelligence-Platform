export interface User {
  id: number;
  email: string;
  full_name: string;
  organization: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

export interface DocumentMetadata {
  title: string;
  author: string;
  organization: string;
  document_date: string;
  document_type: string;
  page_count: number;
  entities: {
    organizations?: string[];
    people?: string[];
    dates?: string[];
    emails?: string[];
  };
  financial_amounts: string[];
  contract_dates: string[];
  parties_involved: string[];
  clauses: Array<{
    clause_name: string;
    page_number: number;
    content: string;
  }>;
  raw_file_metadata: Record<string, unknown>;
}

export interface DocumentPage {
  page_number: number;
  section_title: string;
  raw_text: string;
  ocr_text: string;
  combined_text: string;
  is_scanned: boolean;
  ocr_confidence?: number | null;
  tables_json: Array<{
    table_index: number;
    sheet_name?: string;
    page_number: number;
    rows: string[][];
    row_count: number;
    col_count: number;
  }>;
  word_count: number;
}

export interface ProcessingJob {
  job_uid: string;
  document_id: number;
  status: string;
  progress: number;
  current_stage: string;
  stages_log: Array<{
    stage: string;
    progress: number;
    timestamp: string;
    detail?: string;
  }>;
  error_message?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
}

export interface DocumentItem {
  id: number;
  filename: string;
  original_filename: string;
  file_type: string;
  mime_type: string;
  file_size: number;
  category: string;
  classification_confidence: number;
  page_count: number;
  processing_status: string;
  processing_progress: number;
  current_stage: string;
  error_message?: string | null;
  ocr_used: boolean;
  ocr_pages_count: number;
  tables_count: number;
  processing_time_ms: number;
  summary?: string | null;
  summary_mode?: string | null;
  created_at: string;
  updated_at: string;
  metadata_record?: DocumentMetadata | null;
}

export interface DocumentDetail extends DocumentItem {
  pages: DocumentPage[];
  chunks_count: number;
  latest_job?: ProcessingJob | null;
}

export interface Citation {
  document_id: number;
  document_name: string;
  page_number: number;
  section_title: string;
  chunk_id: string;
  excerpt: string;
  score: number;
  chunk_type: string;
}

export interface ChatMessage {
  id: number;
  session_id: number;
  role: "user" | "assistant";
  content: string;
  citations: Citation[];
  evidence_sufficient: boolean;
  generation_mode: string;
  confidence_score: number;
  latency_ms: number;
  created_at: string;
}

export interface ChatSession {
  id: number;
  title: string;
  document_ids: number[];
  created_at: string;
  updated_at: string;
  messages: ChatMessage[];
}

export interface ComparisonRecord {
  id: number;
  title: string;
  document_ids: number[];
  summary: {
    documents_compared: Array<{ id: number; name: string; file_type: string }>;
    total_added_blocks: number;
    total_removed_blocks: number;
    total_modified_blocks: number;
    avg_similarity_percentage: number;
  };
  diff_details: {
    pairwise: Array<{
      base_document: { id: number; name: string; file_type: string };
      target_document: { id: number; name: string; file_type: string };
      similarity_percentage: number;
      unchanged_blocks: number;
      added_count: number;
      removed_count: number;
      modified_count: number;
      table_count_change: { base_tables: number; target_tables: number };
      added: Array<{ text: string; target_page: number; section: string }>;
      removed: Array<{ text: string; base_page: number; section: string }>;
      modified: Array<{
        base_text: string;
        target_text: string;
        base_page: number;
        target_page: number;
        similarity: number;
      }>;
      financial_changes: { only_in_base: string[]; only_in_target: string[]; shared: string[] };
      date_changes: { only_in_base: string[]; only_in_target: string[] };
      entity_changes: { only_in_base: string[]; only_in_target: string[] };
    }>;
  };
  created_at: string;
}

export interface ContractComparisonRow {
  clause_name: string;
  version_1_content: string;
  version_2_content: string;
  version_3_content: string;
  change_type: string;
  severity: string;
  explanation: string;
  source_document: string;
  page_number: number;
}

export interface ContractReport {
  id: number;
  title: string;
  version1_doc_id?: number | null;
  version2_doc_id?: number | null;
  version3_doc_id?: number | null;
  comparison_table: ContractComparisonRow[];
  consolidated_report: {
    versions: Record<string, { id: number; name: string }>;
    executive_summary: string;
    summary_counts: {
      total_clauses_analyzed: number;
      unchanged: number;
      modified: number;
      missing_or_partial: number;
      contradictions: number;
      financial_changes: number;
      contractual_changes: number;
    };
    major_changes: ContractComparisonRow[];
    missing_information: ContractComparisonRow[];
    contradictions: ContractComparisonRow[];
    financial_differences: ContractComparisonRow[];
    contractual_differences: ContractComparisonRow[];
    risk_observations: string[];
    legal_disclaimer: string;
    insufficient_evidence_notices: string[];
    evidence_references: Array<{
      clause_name: string;
      change_type: string;
      source_document: string;
      page_number: number;
    }>;
  };
  generation_mode: string;
  created_at: string;
}

export interface EvaluationResult {
  id: number;
  run_name: string;
  total_questions: number;
  answer_correctness: number;
  retrieval_relevance: number;
  citation_correctness: number;
  evidence_coverage: number;
  unsupported_answer_rate: number;
  avg_latency_ms: number;
  question_results: Array<{
    question: string;
    should_be_unanswerable: boolean;
    answer_preview: string;
    evidence_sufficient: boolean;
    citations_count: number;
    answer_correctness: number;
    retrieval_relevance: number;
    citation_correctness: number;
    evidence_coverage: number;
    unsupported_hallucination: boolean;
    latency_ms: number;
  }>;
  generation_mode: string;
  created_at: string;
}

export interface DashboardAnalytics {
  kpis: {
    total_documents: number;
    documents_processed: number;
    documents_waiting: number;
    documents_failed: number;
    processing_success_rate: number | null;
    total_pages_analyzed: number;
    ocr_pages_analyzed: number;
    tables_extracted: number;
    ai_queries_completed: number;
    grounded_queries_count: number;
    live_citation_coverage: number | null;
    avg_processing_time_ms: number | null;
    avg_ocr_confidence_pct: number | null;
    comparisons_count: number;
    contract_analyses_count: number;
  };
  category_distribution: Array<{ name: string; value: number }>;
  file_type_distribution: Array<{ name: string; value: number }>;
  ai_usage_series: Array<{ date: string; documents: number; queries: number }>;
  recent_activity: Array<{
    id: string;
    type: string;
    title: string;
    status: string;
    detail: string;
    timestamp: string;
  }>;
  latest_evaluation: EvaluationResult | null;
}

export interface LLMSettings {
  llm_provider: string;
  openai_model: string;
  openai_base_url: string;
  gemini_model: string;
  ollama_base_url: string;
  ollama_model: string;
  openai_configured: boolean;
  gemini_configured: boolean;
  embedding_backend: string;
  vector_db_backend: string;
  ocr_backend: string;
}
