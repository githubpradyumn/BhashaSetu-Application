import {
  DocumentsResponse,
  HealthResponse,
  IndexResponse,
  QueryRequest,
  QueryResponse,
  UploadResponse,
} from "../types";

export const API_BASE_URL = (
  (import.meta.env.DEV ? import.meta.env.VITE_API_BASE_URL : "") || ""
).replace(/\/$/, "");

export class ApiError extends Error {
  status: number;
  detail?: string;

  constructor(message: string, status: number, detail?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = await response.text();
    let detail = body;
    try {
      const errJson = JSON.parse(body);
      detail = typeof errJson.detail === 'string' ? errJson.detail : JSON.stringify(errJson.detail || errJson.message || errJson);
    } catch {
      // Keep plain-text errors from the API or development proxy.
    }
    throw new ApiError(
      detail || `Request failed with status ${response.status}`,
      response.status,
      detail,
    );
  }
  return response.json();
}

export const api = {
  async deleteDocument(name: string) {
    return handleResponse(await fetch(`${API_BASE_URL}/api/documents/${encodeURIComponent(name)}`, { method: 'DELETE' }));
  },
  /**
   * Health check
   */
  async getHealth(): Promise<HealthResponse> {
    const res = await fetch(`${API_BASE_URL}/api/health`, { signal: AbortSignal.timeout(10000) });
    return handleResponse<HealthResponse>(res);
  },

  /**
   * List uploaded documents
   */
  async getDocuments(): Promise<DocumentsResponse> {
    const res = await fetch(`${API_BASE_URL}/api/documents`, { signal: AbortSignal.timeout(10000) });
    return handleResponse<DocumentsResponse>(res);
  },

  /**
   * Upload multiple PDF files
   */
  async uploadFiles(files: File[]): Promise<UploadResponse> {
    const formData = new FormData();
    for (const file of files) {
      formData.append("files", file);
    }

    const res = await fetch(`${API_BASE_URL}/api/upload`, {
      method: "POST",
      body: formData,
    });
    return handleResponse<UploadResponse>(res);
  },

  /**
   * Index all uploaded documents
   */
  async indexDocuments(reset: boolean = false, mode: string = 'offline'): Promise<IndexResponse> {
    const res = await fetch(`${API_BASE_URL}/api/index?reset=${reset}&mode=${mode}`, {
      method: "POST",
    });
    return handleResponse<IndexResponse>(res);
  },

  /**
   * Send a multilingual question
   */
  async query(payload: QueryRequest): Promise<QueryResponse> {
    const res = await fetch(`${API_BASE_URL}/api/query`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });
    return handleResponse<QueryResponse>(res);
  },

  /**
   * Resolve a document URL relative to API_BASE_URL
   */
  resolveUrl(url: string | null | undefined): string | null {
    if (!url) return null;
    if (url.startsWith("http://") || url.startsWith("https://")) {
      return url;
    }
    const cleanPath = url.startsWith("/") ? url : `/${url}`;
    return `${API_BASE_URL}${cleanPath}`;
  },
};
