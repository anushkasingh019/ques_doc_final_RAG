export interface DependencyStatus {
  nvidia_configured: boolean;
  nvidia_model: string;
  mongodb_configured: boolean;
  mongodb_connected: boolean;
  mongodb_error: string | null;
  qdrant_ready: boolean;
  embeddings_ready: boolean;
}

export interface HealthResponse {
  status: string;
  app_name: string;
  version: string;
  dependencies: DependencyStatus;
}

export interface DocumentRecord {
  document_id: string;
  original_filename: string;
  file_size: number;
  content_hash: string;
  storage_key: string;
  upload_timestamp: string;
  processing_status: "pending" | "processing" | "ready" | "failed";
  indexing_status: "pending" | "indexing" | "indexed" | "failed";
  page_count: number;
  chunk_count: number;
  error_message: string | null;
}

export interface DocumentListResponse {
  documents: DocumentRecord[];
  total: number;
}

export interface DocumentUploadResponse {
  document: DocumentRecord;
  reused_existing: boolean;
  message: string;
}

export interface DocumentDeleteResponse {
  document_id: string;
  deleted_from_db: boolean;
  deleted_from_storage: boolean;
  deleted_from_vectors: boolean;
  partial_failure: boolean;
  message: string;
}

export interface SourceReference {
  document_id: string;
  document_filename: string;
  page_number: number | null;
  chunk_index: number | null;
  excerpt: string;
  score: number | null;
}

export interface QuestionCandidate {
  candidate_index: number;
  question_number: number;
  marker: string;
  question_text: string;
  page_number: number | null;
}

export interface AskResponse {
  status: "answered" | "ambiguous";
  interaction_id: string | null;
  document_id: string;
  document_filename: string;
  question_mode: "free_text" | "question_number";
  requested_question_number: number | null;
  detected_question_text: string | null;
  user_question: string;
  answer: string | null;
  sources: SourceReference[];
  candidates: QuestionCandidate[];
  message: string | null;
  model_name: string | null;
  history_saved: boolean;
}

export interface HistoryItem {
  interaction_id: string;
  document_id: string;
  document_filename: string;
  question_mode: "free_text" | "question_number";
  requested_question_number: number | null;
  detected_question_text: string | null;
  user_question: string;
  generated_answer: string;
  sources: SourceReference[];
  created_at: string;
  model_name: string | null;
}

export interface HistoryListResponse {
  items: HistoryItem[];
  total: number;
}

export interface ClearHistoryResponse {
  deleted_count: number;
  message: string;
}
