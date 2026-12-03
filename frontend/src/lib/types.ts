export interface BackendHealthResponse {
  status: string;
  environment: string;
  database_connected: boolean;
  pgvector_enabled: boolean;
  database_detail: string;
  mcp_server_reachable: boolean;
  mcp_tool_count: number;
}

export interface LLMStatusResponse {
  ollama_reachable: boolean;
  base_url: string;
  configured_model: string;
  model_available: boolean;
  available_models: string[];
  mcp_tools_count: number;
  detail: string;
}

export interface LabServiceItem {
  service: string;
  container_name: string;
  state: string;
  health: string;
  status: string;
  publishers: Array<Record<string, unknown>>;
}

export interface ProjectServicesResponse {
  ok: boolean;
  project: string;
  allowed_services: string[];
  services: LabServiceItem[];
  observed_at: string;
  error?: string;
}

export interface ContainerStatusResponse {
  ok: boolean;
  service: string;
  container_name: string;
  container_id?: string;
  image?: string;
  running: boolean;
  status?: string;
  exit_code?: number;
  oom_killed?: boolean;
  restart_count?: number;
  started_at?: string;
  finished_at?: string;
  health_status?: string;
  observed_at: string;
  error?: string;
}

export interface ContainerLogsResponse {
  ok: boolean;
  service: string;
  container_name: string;
  tail_requested: number;
  line_count: number;
  logs: string[];
  observed_at: string;
  error?: string;
}

export interface ServiceHealthResponse {
  ok: boolean;
  service: string;
  overall_healthy: boolean;
  container_running: boolean;
  container_health: string;
  http_check: {
    url: string;
    reachable: boolean;
    status_code: number | null;
    healthy: boolean;
    body?: string;
    error?: string;
  } | null;
  observed_at: string;
}

export interface ServiceDependenciesResponse {
  ok: boolean;
  service: string;
  depends_on: string[];
  dependencies: Array<{
    service: string;
    running: boolean;
    status: string | null;
    health_status: string | null;
    ok: boolean;
  }>;
  observed_at: string;
}

export interface MCPToolInfo {
  name: string;
  description: string;
  input_schema: Record<string, unknown>;
}

export interface ToolExecutionSummary {
  id: string;
  incident_id: string | null;
  tool_name: string;
  arguments: Record<string, unknown>;
  status: string;
  is_write_action: boolean;
  duration_ms: number | null;
  result: Record<string, unknown> | null;
  error_message: string | null;
  created_at: string;
}

export interface IncidentResponse {
  id: string;
  title: string;
  description: string;
  status: string;
  severity: string;
  target_service: string | null;
  thread_id: string | null;
  observations: Array<Record<string, unknown>>;
  hypotheses: Array<Record<string, unknown>>;
  confirmed_diagnosis: string | null;
  proposed_action: Record<string, unknown> | null;
  executed_action: Record<string, unknown> | null;
  verified_outcome: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export interface IncidentDetailResponse extends IncidentResponse {
  tool_executions: ToolExecutionSummary[];
}

export interface TimelineEvent {
  agent: string;
  status: string;
  timestamp: string;
  detail: string;
}

export interface StartInvestigationResponse {
  incident_id: string;
  thread_id: string;
  status: string;
}

export interface InvestigationStateResponse {
  incident_id: string | null;
  thread_id: string | null;
  incident_type: string | null;
  investigation_plan: string[];
  selected_agents: string[];
  investigation_status: string | null;
  pending_action_id: string | null;
  approval_decision: string | null;
  verification_outcome: string | null;
  services_inspected: string[];
  retrieved_document_citations: string[];
  root_cause_hypotheses: string[];
  confidence_level: string | null;
  timeline: TimelineEvent[];
  final_report: Record<string, unknown> | null;
}

export interface RemediationProposalResponse {
  action_id: string;
  incident_id: string;
  thread_id: string;
  action_type: string;
  target_project: string;
  target_service: string;
  target_container: string;
  action_description: string;
  justification: string;
  supporting_evidence: string[];
  risk_level: string;
  expected_result: string;
  approval_payload_hash: string;
  approval_status: string;
  decision_by: string | null;
  decision_note: string | null;
  decided_at: string | null;
  expires_at: string;
  executed_at: string | null;
  execution_result: Record<string, unknown> | null;
  verification_outcome: string | null;
  verification_details: Record<string, unknown> | null;
  created_at: string;
}

export interface ApprovalActionResultResponse {
  approval: RemediationProposalResponse;
  investigation_status: string;
  verification_outcome: string | null;
  final_report: Record<string, unknown> | null;
}

export interface DocumentResponse {
  id: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  status: string;
  content_hash: string | null;
  source_reference: string | null;
  metadata_json: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface DocumentListResponse {
  total: number;
  limit: number;
  offset: number;
  items: DocumentResponse[];
}

export interface DocumentDetailResponse extends DocumentResponse {
  chunks: Array<{
    id: string;
    chunk_index: number;
    section_title: string | null;
    content: string;
  }>;
}

export interface KnowledgeSearchResponse {
  query: string;
  count: number;
  hits: Array<{
    document_id: string;
    filename: string;
    source_reference: string | null;
    section_title: string | null;
    chunk_index: number;
    similarity: number;
    content: string;
  }>;
}
