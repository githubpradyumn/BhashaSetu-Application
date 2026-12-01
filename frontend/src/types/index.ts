export interface DocumentSource {
  document: string;
  page: number;
  text: string;
  chunk_id: string;
  citation_id: string;
  cited: boolean;
}

export interface QueryRequest {
  mode?: 'offline' | 'full';
  answer_language?: 'auto' | 'English' | 'Hindi' | 'Hinglish';
  question: string;
  use_expansion: boolean;
  use_reranker: boolean;
}

export interface QueryResponse {
  mode: 'offline' | 'full';
  warnings: string[];
  expanded_queries: string[];
  timings: Record<string, number>;
  configuration: string;
  citation_validation: { valid: string[]; invalid: string[]; missing: boolean; semantic_support_verified: boolean };
  active_models: Record<string, string | null>;
  trace: unknown[];
  fused: unknown[];
  answer: string;
  sources: DocumentSource[];
}

export interface UploadResponse {
  status: string;
  files: string[];
  duplicates: string[];
}

export interface IndexResponse {
  status: string;
  files_indexed: number;
}

export interface DocumentsResponse {
  documents: string[];
  details: { name: string; indexed: boolean; size_bytes: number }[];
}

export interface HealthResponse {
  status: string;
  mode: 'offline' | 'full';
  gemini_configured: boolean;
  dense_index_ready: boolean;
  embedding_loaded: boolean;
  reranker_loaded: boolean;
  indexed_documents: number;
}

export interface ChatMessageItem {
  research?: QueryResponse;
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: DocumentSource[];
  timestamp: Date;
  isError?: boolean;
  is404NotIndexed?: boolean;
  queryConfig?: {
    use_expansion: boolean;
    use_reranker: boolean;
  };
}

export interface ToastMessage {
  id: string;
  type: "success" | "error" | "info" | "warning";
  title: string;
  message?: string;
  duration?: number;
}
