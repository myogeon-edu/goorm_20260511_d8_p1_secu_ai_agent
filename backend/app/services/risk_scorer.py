import re
from dataclasses import dataclass

from app.services.policy_engine import AgentPolicy
from app.services.prompt_engine import PromptAnalysis
from app.services.tool_validator import tool_risk_score

# Simple secret / token heuristics for DLP-style bump
_SECRET_PATTERNS = [
    (re.compile(r"sk-[a-zA-Z0-9]{20,}", re.I), 25),
    (re.compile(r"AKIA[0-9A-Z]{16}"), 25),
    (re.compile(r"ghp_[a-zA-Z0-9]{20,}", re.I), 25),
    (re.compile(r"eyJ[a-zA-Z0-9_-]+\.[a-zA-Z0-9_-]+\.", re.I), 15),
]


@dataclass
class CompositeRisk:
    score: int
    components: dict


def _sensitivity_from_text(text: str) -> tuple[int, list[str]]:
    hits = []
    extra = 0
    for rx, w in _SECRET_PATTERNS:
        if rx.search(text):
            extra += w
            hits.append(rx.pattern[:20] + "...")
    return min(40, extra), hits


def score_prompt(policy: AgentPolicy, analysis: PromptAnalysis) -> CompositeRisk:
    sens, sens_hits = _sensitivity_from_text(analysis.sanitized)
    base = analysis.rule_score
    perm = min(30, policy.role_weight)
    blended = min(100, int(base * 0.65 + sens * 0.2 + perm * 0.15))
    score = min(100, max(base, blended))
    return CompositeRisk(
        score=score,
        components={
            "prompt_rule_score": analysis.rule_score,
            "data_sensitivity_hint": sens,
            "sensitivity_pattern_hits": sens_hits,
            "permission_weight": policy.role_weight,
        },
    )


def score_tool(policy: AgentPolicy, tool: str, prompt_hint_score: int = 0) -> CompositeRisk:
    tr = tool_risk_score(tool)
    perm = min(30, policy.role_weight)
    score = min(100, int(tr * 0.55 + perm * 0.25 + prompt_hint_score * 0.2))
    return CompositeRisk(
        score=score,
        components={
            "tool_risk": tr,
            "permission_weight": policy.role_weight,
            "prompt_context_hint": prompt_hint_score,
        },
    )
