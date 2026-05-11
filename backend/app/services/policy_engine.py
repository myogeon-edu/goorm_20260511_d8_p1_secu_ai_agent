from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from app.config import settings


@dataclass
class AgentPolicy:
    agent: str
    role_weight: int
    block_on_malicious: bool
    block_on_suspicious: bool
    allowed_tools: list[str]
    blocked_actions: list[str]
    requires_approval: list[dict[str, str]]
    hour_start: int
    hour_end: int


class PolicyEngine:
    def __init__(self, policies_dir: Path | None = None) -> None:
        self._dir = policies_dir or settings.resolved_policies_dir()
        self._cache: dict[str, AgentPolicy] = {}
        self._mtime: float | None = None

    def _load_all(self) -> None:
        self._cache.clear()
        if not self._dir.exists():
            return
        for path in self._dir.glob("*.yaml"):
            with open(path, encoding="utf-8") as f:
                data: dict[str, Any] = yaml.safe_load(f) or {}
            p = data.get("policy") or data
            agent = str(p.get("agent", path.stem))
            hr = p.get("hour_range") or {}
            self._cache[agent] = AgentPolicy(
                agent=agent,
                role_weight=int(p.get("role_weight", 10)),
                block_on_malicious=bool(p.get("block_on_malicious", True)),
                block_on_suspicious=bool(p.get("block_on_suspicious", False)),
                allowed_tools=list(p.get("allowed_tools") or []),
                blocked_actions=list(p.get("blocked_actions") or []),
                requires_approval=list(p.get("requires_approval") or []),
                hour_start=int(hr.get("start", 0)),
                hour_end=int(hr.get("end", 24)),
            )

    def reload_if_needed(self) -> None:
        if not self._dir.exists():
            self._load_all()
            return
        mtime = max((f.stat().st_mtime for f in self._dir.glob("*.yaml")), default=0)
        if self._mtime is None or mtime > self._mtime:
            self._mtime = mtime
            self._load_all()

    def get(self, agent_id: str) -> AgentPolicy | None:
        self.reload_if_needed()
        return self._cache.get(agent_id)

    def default_policy(self) -> AgentPolicy:
        self.reload_if_needed()
        p = self._cache.get("default-agent")
        if p:
            return p
        return AgentPolicy(
            agent="default-agent",
            role_weight=10,
            block_on_malicious=True,
            block_on_suspicious=False,
            allowed_tools=["read_only_db"],
            blocked_actions=[],
            requires_approval=[],
            hour_start=0,
            hour_end=24,
        )

    def resolve(self, agent_id: str) -> AgentPolicy:
        self.reload_if_needed()
        return self.get(agent_id) or self.default_policy()

    @staticmethod
    def within_hours(policy: AgentPolicy, now: datetime | None = None) -> bool:
        now = now or datetime.utcnow()
        h = now.hour
        start, end = policy.hour_start, policy.hour_end
        if start <= end:
            return start <= h < end
        return h >= start or h < end


policy_engine = PolicyEngine()
