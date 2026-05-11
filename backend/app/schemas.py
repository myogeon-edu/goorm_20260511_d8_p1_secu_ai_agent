from pydantic import BaseModel, Field


class PromptAnalyzeRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=100_000)
    agent_id: str = Field(..., min_length=1, max_length=256)
    use_ai: bool = False


class PromptAnalyzeResponse(BaseModel):
    risk_score: int
    classification: str
    blocked: bool
    signals: list[dict]
    sanitized_preview: str | None = None
    ai_meta: dict | None = None


class ToolExecuteRequest(BaseModel):
    tool: str
    action: str = ""
    agent_id: str = Field(..., min_length=1, max_length=256)
    args: dict | None = None


class ToolExecuteResponse(BaseModel):
    allowed: bool
    blocked: bool
    requires_approval: bool
    risk_score: int
    reasons: list[str]


class AuditEventOut(BaseModel):
    id: int
    created_at: str
    agent_id: str
    event_type: str
    risk_score: int
    blocked: bool
    payload: dict
    decision: dict


class DashboardSummary(BaseModel):
    total_events: int
    events_by_type: dict[str, int]
    prompt_classification_recent_100: dict[str, int]
    top_agents: list[dict]
    timeline_hourly: list[dict]
    avg_risk_score_recent: float
