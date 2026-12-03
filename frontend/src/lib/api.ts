import type {
  ApprovalActionResultResponse,
  BackendHealthResponse,
  ContainerLogsResponse,
  ContainerStatusResponse,
  DocumentDetailResponse,
  DocumentListResponse,
  DocumentResponse,
  IncidentDetailResponse,
  IncidentResponse,
  InvestigationStateResponse,
  KnowledgeSearchResponse,
  LLMStatusResponse,
  MCPToolInfo,
  ProjectServicesResponse,
  RemediationProposalResponse,
  ServiceDependenciesResponse,
  ServiceHealthResponse,
  StartInvestigationResponse,
  ToolExecutionSummary,
} from "./types";

const DEFAULT_API_URL = "http://127.0.0.1:8000";

export function getApiBaseUrl(): string {
  return (process.env.NEXT_PUBLIC_API_URL || DEFAULT_API_URL).replace(/\/$/, "");
}

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

async function request<T>(
  path: string,
  options: RequestInit & { timeoutMs?: number } = {},
): Promise<T> {
  const { timeoutMs = 20000, ...init } = options;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const resp = await fetch(`${getApiBaseUrl()}${path}`, {
      ...init,
      signal: controller.signal,
      headers: {
        ...(init.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
        ...(init.headers || {}),
      },
    });

    if (!resp.ok) {
      let detail = `HTTP ${resp.status}`;
      try {
        const body = await resp.json();
        detail = typeof body?.detail === "string" ? body.detail : JSON.stringify(body);
      } catch {
        // ignore parse failure
      }
      throw new ApiError(resp.status, detail);
    }

    return (await resp.json()) as T;
  } catch (err) {
    if (err instanceof ApiError) throw err;
    if (err instanceof Error && err.name === "AbortError") {
      throw new ApiError(408, "Request timed out while contacting OpsPilot backend.");
    }
    throw new ApiError(
      0,
      err instanceof Error ? err.message : "Network error contacting OpsPilot backend.",
    );
  } finally {
    clearTimeout(timer);
  }
}

export const api = {
  // Health & LLM
  getHealth: () => request<BackendHealthResponse>("/api/v1/health"),
  getLLMStatus: () => request<LLMStatusResponse>("/api/v1/llm/status"),

  // Infrastructure (MCP)
  listServices: () => request<ProjectServicesResponse>("/api/v1/infrastructure/services"),
  getServiceStatus: (service: string) =>
    request<ContainerStatusResponse>(`/api/v1/infrastructure/services/${encodeURIComponent(service)}/status`),
  getServiceHealth: (service: string) =>
    request<ServiceHealthResponse>(`/api/v1/infrastructure/services/${encodeURIComponent(service)}/health`),
  getServiceLogs: (service: string, tail = 50) =>
    request<ContainerLogsResponse>(`/api/v1/infrastructure/services/${encodeURIComponent(service)}/logs?tail=${tail}`),
  getServiceDependencies: (service: string) =>
    request<ServiceDependenciesResponse>(`/api/v1/infrastructure/services/${encodeURIComponent(service)}/dependencies`),

  // Tools & Audit
  listAvailableTools: () => request<MCPToolInfo[]>("/api/v1/tools/available"),
  listToolExecutions: (limit = 30) =>
    request<ToolExecutionSummary[]>(`/api/v1/tools/executions?limit=${limit}`),

  // Incidents & Multi-Agent Investigations
  listIncidents: (limit = 50) => request<IncidentResponse[]>(`/api/v1/incidents?limit=${limit}`),
  getIncident: (id: string) => request<IncidentDetailResponse>(`/api/v1/assistant/investigations/${id}`),
  startInvestigation: (question: string) =>
    request<StartInvestigationResponse>("/api/v1/assistant/investigations/start", {
      method: "POST",
      body: JSON.stringify({ question }),
    }),
  getInvestigationState: (id: string) =>
    request<InvestigationStateResponse>(`/api/v1/assistant/investigations/${id}/state`),

  // Approvals (Phase 6)
  listApprovals: () => request<RemediationProposalResponse[]>("/api/v1/assistant/approvals"),
  listPendingApprovals: () =>
    request<RemediationProposalResponse[]>("/api/v1/assistant/approvals/pending"),
  getApproval: (actionId: string) =>
    request<RemediationProposalResponse>(`/api/v1/assistant/approvals/${encodeURIComponent(actionId)}`),
  approveAction: (actionId: string, note?: string) =>
    request<ApprovalActionResultResponse>(
      `/api/v1/assistant/approvals/${encodeURIComponent(actionId)}/approve`,
      {
        method: "POST",
        timeoutMs: 60000,
        body: JSON.stringify({ note: note || null }),
      },
    ),
  rejectAction: (actionId: string, note?: string) =>
    request<ApprovalActionResultResponse>(
      `/api/v1/assistant/approvals/${encodeURIComponent(actionId)}/reject`,
      {
        method: "POST",
        body: JSON.stringify({ note: note || null }),
      },
    ),

  // Knowledge Base (RAG)
  listDocuments: (limit = 50, offset = 0) =>
    request<DocumentListResponse>(`/api/v1/documents?limit=${limit}&offset=${offset}`),
  getDocument: (id: string) => request<DocumentDetailResponse>(`/api/v1/documents/${id}`),
  uploadDocument: (file: File, sourceReference?: string) => {
    const form = new FormData();
    form.append("file", file);
    if (sourceReference) form.append("source_reference", sourceReference);
    return request<{ document: DocumentResponse; duplicate: boolean }>(
      "/api/v1/documents/upload",
      { method: "POST", body: form, timeoutMs: 60000 },
    );
  },
  reindexDocument: (id: string) =>
    request<DocumentResponse>(`/api/v1/documents/${id}/reindex`, {
      method: "POST",
      timeoutMs: 60000,
    }),
  deleteDocument: (id: string) =>
    request<{ status: string; document_id: string }>(`/api/v1/documents/${id}`, {
      method: "DELETE",
    }),
  searchKnowledge: (query: string, topK = 4, similarityThreshold = 0.35) =>
    request<KnowledgeSearchResponse>("/api/v1/knowledge/search", {
      method: "POST",
      body: JSON.stringify({
        query,
        top_k: topK,
        similarity_threshold: similarityThreshold,
      }),
    }),
};
