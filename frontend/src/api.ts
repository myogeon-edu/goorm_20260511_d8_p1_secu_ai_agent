const base = "";

export type PromptAnalyzeResult = {
  risk_score: number;
  classification: string;
  blocked: boolean;
  signals: { id: string; weight: number }[];
  sanitized_preview: string | null;
  ai_meta: Record<string, unknown> | null;
};

export async function analyzePrompt(body: {
  prompt: string;
  agent_id: string;
  use_ai: boolean;
}): Promise<PromptAnalyzeResult> {
  const r = await fetch(`${base}/api/v1/prompt/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export type ToolExecuteResult = {
  allowed: boolean;
  blocked: boolean;
  requires_approval: boolean;
  risk_score: number;
  reasons: string[];
};

export async function executeTool(body: {
  tool: string;
  action: string;
  agent_id: string;
  args?: Record<string, unknown>;
}): Promise<ToolExecuteResult> {
  const r = await fetch(`${base}/api/v1/tool/execute`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export type AuditEvent = {
  id: number;
  created_at: string;
  agent_id: string;
  event_type: string;
  risk_score: number;
  blocked: boolean;
  payload: Record<string, unknown>;
  decision: Record<string, unknown>;
};

export async function fetchAudit(params: URLSearchParams): Promise<AuditEvent[]> {
  const r = await fetch(`${base}/api/v1/audit/events?${params.toString()}`);
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export type DashboardSummary = {
  total_events: number;
  events_by_type: Record<string, number>;
  prompt_classification_recent_100: Record<string, number>;
  top_agents: { agent_id: string; count: number }[];
  timeline_hourly: { hour: string; count: number }[];
  avg_risk_score_recent: number;
};

export async function fetchDashboard(): Promise<DashboardSummary> {
  const r = await fetch(`${base}/api/v1/dashboard/summary`);
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}
