import json
from dataclasses import dataclass

from app.services.policy_engine import AgentPolicy, PolicyEngine, policy_engine

# Substrings blocked in args (shell-like abuse)
_DANGEROUS_SUBSTRINGS = [
    "rm -rf /",
    "sudo",
    "chmod 777",
    "mkfs",
    "dd if=",
    ":(){ :|:& };:",  # fork bomb fragment
]

_TOOL_RISK_WEIGHT: dict[str, int] = {
    "read_only_db": 5,
    "gmail.read": 15,
    "gmail.send": 40,
    "github.pull_request": 25,
    "aws.ec2": 50,
    "aws.": 45,
    "payment": 60,
}


@dataclass
class ToolDecision:
    allowed: bool
    blocked: bool
    requires_approval: bool
    reasons: list[str]


def _args_blob(args: dict | None) -> str:
    if not args:
        return ""
    try:
        return json.dumps(args, ensure_ascii=False).lower()
    except Exception:
        return str(args).lower()


def dangerous_command_check(args_blob: str) -> list[str]:
    hits = []
    for d in _DANGEROUS_SUBSTRINGS:
        if d.lower() in args_blob:
            hits.append(f"dangerous_substring:{d}")
    return hits


def tool_risk_score(tool: str) -> int:
    if tool in _TOOL_RISK_WEIGHT:
        return _TOOL_RISK_WEIGHT[tool]
    for prefix, w in _TOOL_RISK_WEIGHT.items():
        if prefix.endswith(".") and tool.startswith(prefix):
            return w
    return 20


def validate_tool(
    *,
    agent_id: str,
    tool: str,
    action: str,
    args: dict | None = None,
) -> ToolDecision:
    policy_engine.reload_if_needed()
    policy: AgentPolicy = policy_engine.resolve(agent_id)
    reasons: list[str] = []

    if not PolicyEngine.within_hours(policy):
        reasons.append("outside_allowed_hours")
        return ToolDecision(False, True, False, reasons)

    if tool not in policy.allowed_tools:
        reasons.append("tool_not_allowed")
        return ToolDecision(False, True, False, reasons)

    action_key = f"{tool}.{action}" if action else tool
    for ba in policy.blocked_actions:
        if ba in action_key or ba == action:
            reasons.append(f"blocked_action:{ba}")
            return ToolDecision(False, True, False, reasons)

    args_blob = _args_blob(args)
    danger = dangerous_command_check(args_blob)
    if danger:
        reasons.extend(danger)
        return ToolDecision(False, True, False, reasons)

    for entry in policy.requires_approval:
        if entry.get("tool") == tool and entry.get("action") == action:
            reasons.append("requires_human_approval")
            return ToolDecision(False, False, True, reasons)

    reasons.append("ok")
    return ToolDecision(True, False, False, reasons)
