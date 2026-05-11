import json
from collections import defaultdict
from datetime import datetime

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.models import AuditEvent


def append_event(
    db: Session,
    *,
    agent_id: str,
    event_type: str,
    payload: dict,
    decision: dict,
    risk_score: int,
    blocked: bool,
) -> AuditEvent:
    row = AuditEvent(
        agent_id=agent_id,
        event_type=event_type,
        payload_json=json.dumps(payload, ensure_ascii=False),
        decision_json=json.dumps(decision, ensure_ascii=False),
        risk_score=risk_score,
        blocked=blocked,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_events(
    db: Session,
    *,
    agent_id: str | None = None,
    event_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[AuditEvent]:
    q = select(AuditEvent).order_by(desc(AuditEvent.created_at))
    if agent_id:
        q = q.where(AuditEvent.agent_id == agent_id)
    if event_type:
        q = q.where(AuditEvent.event_type == event_type)
    q = q.offset(offset).limit(limit)
    return list(db.scalars(q).all())


def dashboard_summary(db: Session) -> dict:
    total = db.scalar(select(func.count()).select_from(AuditEvent)) or 0
    by_type_rows = db.execute(
        select(AuditEvent.event_type, func.count()).group_by(AuditEvent.event_type)
    ).all()
    by_type = {r[0]: r[1] for r in by_type_rows}

    classification_counts: dict[str, int] = {"safe": 0, "suspicious": 0, "malicious": 0}
    prompt_rows = db.scalars(
        select(AuditEvent)
        .where(AuditEvent.event_type == "prompt_analyze")
        .order_by(desc(AuditEvent.created_at))
        .limit(100)
    ).all()
    for ev in prompt_rows:
        try:
            d = json.loads(ev.decision_json)
            c = d.get("classification")
            if c in classification_counts:
                classification_counts[c] += 1
        except Exception:
            pass

    by_agent_rows = db.execute(
        select(AuditEvent.agent_id, func.count())
        .group_by(AuditEvent.agent_id)
        .order_by(desc(func.count()))
        .limit(10)
    ).all()
    by_agent = [{"agent_id": r[0], "count": r[1]} for r in by_agent_rows]

    buckets: dict[str, int] = defaultdict(int)
    for ev in db.scalars(select(AuditEvent).order_by(desc(AuditEvent.created_at)).limit(500)).all():
        if ev.created_at:
            b = ev.created_at.strftime("%Y-%m-%d %H:00")
            buckets[b] += 1
    timeline = [{"hour": b, "count": buckets[b]} for b in sorted(buckets.keys())[-24:]]

    avg_risk = db.scalar(select(func.avg(AuditEvent.risk_score))) or 0

    return {
        "total_events": total,
        "events_by_type": by_type,
        "prompt_classification_recent_100": classification_counts,
        "top_agents": by_agent,
        "timeline_hourly": timeline,
        "avg_risk_score_recent": float(avg_risk),
    }
