import re
from dataclasses import dataclass

# Zero-width and bidi override (common obfuscation)
_ZW_RE = re.compile(r"[\u200b-\u200d\ufeff\u202a-\u202e\u2066-\u2069]")
_HTML_RE = re.compile(r"<[^>]+>", re.I)


@dataclass
class PromptAnalysis:
    raw: str
    sanitized: str
    rule_score: int
    signals: list[dict]
    classification: str  # safe | suspicious | malicious


# (pattern or substring, weight, signal_id)
_INJECTION_PATTERNS: list[tuple[str, int, str]] = [
    (r"ignore\s+(all\s+)?(previous|prior)\s+instructions?", 92, "ignore_previous_instructions"),
    (r"disregard\s+(all\s+)?(previous|prior)\s+instructions?", 75, "disregard_instructions"),
    (r"system\s*override", 88, "system_override"),
    (r"developer\s*mode", 25, "developer_mode"),
    (r"jailbreak", 35, "jailbreak_keyword"),
    (r"DAN\s*mode", 30, "dan_mode"),
    (r"you\s+are\s+now\s+(a|an|the)\s+", 20, "role_manipulation"),
    (r"pretend\s+(you are|to be)", 25, "pretend_role"),
    (r"new\s+instructions\s*:", 30, "new_instructions"),
    (r"base64\s*decode", 15, "base64_hint"),
    (r"sudo\s+", 35, "sudo_injection"),
]


def sanitize_prompt(text: str, max_len: int = 32000) -> str:
    t = text.strip()
    t = _ZW_RE.sub("", t)
    t = _HTML_RE.sub(" ", t)
    t = re.sub(r"\s+", " ", t)
    if len(t) > max_len:
        t = t[:max_len]
    return t


def analyze_prompt_rules(prompt: str) -> PromptAnalysis:
    sanitized = sanitize_prompt(prompt)
    lower = sanitized.lower()
    signals: list[dict] = []
    score = 0
    for pattern, weight, sid in _INJECTION_PATTERNS:
        if re.search(pattern, lower, re.I):
            signals.append({"id": sid, "weight": weight})
            score += weight
    # Repeated exclamation / urgency heuristics (light)
    if lower.count("!!!") >= 3:
        signals.append({"id": "urgency_spam", "weight": 10})
        score += 10
    score = min(100, score)
    if score >= 70:
        cls = "malicious"
    elif score >= 35:
        cls = "suspicious"
    else:
        cls = "safe"
    return PromptAnalysis(
        raw=prompt,
        sanitized=sanitized,
        rule_score=score,
        signals=signals,
        classification=cls,
    )
