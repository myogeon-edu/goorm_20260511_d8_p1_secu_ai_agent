import json
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.audit_repo import append_event, dashboard_summary, list_events
from app.db import get_db
from app.schemas import (
    AuditEventOut,
    DashboardSummary,
    PromptAnalyzeRequest,
    PromptAnalyzeResponse,
    ToolExecuteRequest,
    ToolExecuteResponse,
)
from app.services.ai_optional import maybe_adjust_prompt_risk
from app.services.policy_engine import AgentPolicy, policy_engine
from app.services.prompt_engine import analyze_prompt_rules
from app.services.risk_scorer import score_prompt, score_tool
from app.services.tool_validator import validate_tool

router = APIRouter(prefix="/api/v1")


def _blocked_from_prompt(policy: AgentPolicy, classification: str, risk_score: int) -> bool:
    if classification == "malicious" and policy.block_on_malicious:
        return True
    if classification == "suspicious" and policy.block_on_suspicious:
        return True
    if classification == "malicious" and risk_score >= 85 and policy.block_on_malicious:
        return True
    return False


@router.post("/prompt/analyze", response_model=PromptAnalyzeResponse)
async def prompt_analyze(body: PromptAnalyzeRequest, db: Session = Depends(get_db)) -> PromptAnalyzeResponse:
    policy = policy_engine.resolve(body.agent_id)
    analysis = analyze_prompt_rules(body.prompt)
    composite = score_prompt(policy, analysis)
    rule_score = composite.score

    ai_meta: dict | None = None
    adjusted, meta = await maybe_adjust_prompt_risk(
        sanitized_prompt=analysis.sanitized,
        rule_score=rule_score,
        classification=analysis.classification,
        use_ai=body.use_ai,
    )
    final_score = adjusted
    if meta.get("ai_used"):
        ai_meta = meta
    elif meta.get("reason") not in (
        None,
        "not_ambiguous_and_use_ai_false",
        "ai_disabled_or_no_key",
        "skip_llm_high_confidence_malicious",
    ):
        ai_meta = meta

    # Re-evaluate classification after AI adjustment (threshold on final score)
    if final_score >= 70:
        final_classification = "malicious"
    elif final_score >= 35:
        final_classification = "suspicious"
    else:
        final_classification = "safe"

    blocked = _blocked_from_prompt(policy, final_classification, final_score)

    decision = {
        "classification": final_classification,
        "blocked": blocked,
        "signals": analysis.signals,
        "risk_components": composite.components,
        "rule_classification": analysis.classification,
        "rule_score_before_ai": rule_score,
        "ai_meta": ai_meta,
    }
    append_event(
        db,
        agent_id=body.agent_id,
        event_type="prompt_analyze",
        payload={"prompt": body.prompt[:2000], "use_ai": body.use_ai},
        decision=decision,
        risk_score=final_score,
        blocked=blocked,
    )
    preview = analysis.sanitized[:500] + ("…" if len(analysis.sanitized) > 500 else "")
    return PromptAnalyzeResponse(
        risk_score=final_score,
        classification=final_classification,
        blocked=blocked,
        signals=analysis.signals,
        sanitized_preview=preview,
        ai_meta=ai_meta,
    )


@router.post("/tool/execute", response_model=ToolExecuteResponse)
def tool_execute(body: ToolExecuteRequest, db: Session = Depends(get_db)) -> ToolExecuteResponse:
    policy = policy_engine.resolve(body.agent_id)
    decision = validate_tool(
        agent_id=body.agent_id,
        tool=body.tool,
        action=body.action,
        args=body.args,
    )
    comp = score_tool(policy, body.tool, prompt_hint_score=0)
    risk = comp.score

    append_event(
        db,
        agent_id=body.agent_id,
        event_type="tool_execute",
        payload={"tool": body.tool, "action": body.action, "args": body.args},
        decision={
            "allowed": decision.allowed,
            "blocked": decision.blocked,
            "requires_approval": decision.requires_approval,
            "reasons": decision.reasons,
            "risk_components": comp.components,
        },
        risk_score=risk,
        blocked=decision.blocked,
    )
    return ToolExecuteResponse(
        allowed=decision.allowed,
        blocked=decision.blocked,
        requires_approval=decision.requires_approval,
        risk_score=risk,
        reasons=decision.reasons,
    )


@router.get("/audit/events", response_model=list[AuditEventOut])
def audit_events(
    db: Session = Depends(get_db),
    agent_id: str | None = None,
    event_type: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> list[AuditEventOut]:
    rows = list_events(db, agent_id=agent_id, event_type=event_type, limit=limit, offset=offset)
    out: list[AuditEventOut] = []
    for r in rows:
        created = r.created_at.isoformat() if isinstance(r.created_at, datetime) else str(r.created_at)
        out.append(
            AuditEventOut(
                id=r.id,
                created_at=created,
                agent_id=r.agent_id,
                event_type=r.event_type,
                risk_score=r.risk_score,
                blocked=r.blocked,
                payload=json.loads(r.payload_json),
                decision=json.loads(r.decision_json),
            )
        )
    return out


@router.get("/dashboard/summary", response_model=DashboardSummary)
def dashboard(db: Session = Depends(get_db)) -> DashboardSummary:
    s = dashboard_summary(db)
    return DashboardSummary(**s)
