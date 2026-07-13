export type DocumentStatus = 'pending' | 'processing' | 'ready' | 'failed' | 'deleting';
export interface Document {
  id: string;
  original_filename: string;
  storage_path?: string;
  title: string | null;
  mime_type: string;
  file_size_bytes: number;
  sha256: string;
  status: DocumentStatus;
  page_count: number | null;
  chunk_count: number;
  error_message: string | null;
  created_at: string | null;
  updated_at: string | null;
}
export interface PaginatedDocuments {
  items: Document[];
  page: number;
  page_size: number;
  total: number;
  total_pages?: number;
}
export interface RagSource {
  rank: number;
  document_id: string;
  chunk_id: string;
  filename: string;
  page_number: number | null;
  similarity_score: number | null;
  text_preview: string;
  used_for_answer?: boolean;
}
export interface RagQueryRequest {
  question: string;
  document_ids?: string[];
  top_k: number;
}
export interface RagQueryResponse {
  query_id: string;
  answer: string;
  sources: RagSource[];
  model: string;
  latency_ms: number | null;
}
export interface EvaluationRunRequest {
  name: string;
  top_k: number;
  rag_system_ids: string[];
  embedding_model: string;
  chat_models: string[];
  chunk_size_tokens: number;
  chunk_overlap_tokens: number;
}
export interface RagSystemConfig {
  id: string;
  version: string;
  label: string;
  embedding_model: string;
  embedding_dimension: number;
  namespace: string;
  chunk_size_tokens: number;
  chunk_overlap_tokens: number;
  retrieval_strategy: 'dense' | 'hybrid';
  rerank: boolean;
}
export interface RagSystemsResponse {
  systems: RagSystemConfig[];
  embedding_models: string[];
  embedding_dimensions: number[];
  chat_models: string[];
}
export interface EvaluationSummary {
  id: string;
  name: string;
  status: string;
  sample_count: number;
  processed_count?: number;
  total_work_items?: number;
  configuration?: Record<string, unknown>;
  aggregate_metrics:
    ({ systems?: Record<string, Record<string, number | null>> } & Record<string, unknown>) | null;
  error_message?: string | null;
  created_at: string;
  completed_at: string | null;
  results?: EvaluationResult[];
  evaluation_results?: EvaluationResult[];
}
export interface EvaluationResult {
  id?: string;
  question_id?: string | null;
  golden_document_id?: string | null;
  document_title?: string | null;
  question: string;
  generated_answer: string;
  reference_answer: string | null;
  answerable?: boolean | null;
  context_expected?: boolean | null;
  question_type?: string | null;
  difficulty?: string | null;
  supporting_pages?: number[];
  supporting_section?: string | null;
  evidence_text?: string | null;
  expected_citation?: string | null;
  evaluation_notes?: string | null;
  retrieved_contexts: Array<string | EvaluationContext>;
  retrieved_context_count?: number;
  zero_relevant_context?: boolean | null;
  context_status?:
    | 'missing_required'
    | 'retrieved_required'
    | 'expected_none'
    | 'retrieved_for_unanswerable'
    | null;
  scores: Record<string, number | null>;
  rag_system_id?: string;
  latency_ms?: number | null;
}
export interface EvaluationContext {
  rank: number;
  text: string;
  filename: string;
  page_number: number | null;
  similarity_score: number;
  used_for_answer: boolean;
}
export interface HealthResponse {
  status: string;
  version: string;
  dependencies: Record<string, string>;
}
