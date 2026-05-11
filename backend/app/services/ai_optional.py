import json
import logging
from typing import Any

from app.config import settings

logger = logging.getLogger(__name__)


def _ambiguous(classification: str, rule_score: int) -> bool:
    if classification == "suspicious" and 40 <= rule_score < 70:
        return True
    return False


async def maybe_adjust_prompt_risk(
    *,
    sanitized_prompt: str,
    rule_score: int,
    classification: str,
    use_ai: bool,
) -> tuple[int, dict[str, Any]]:
    """
    Returns (adjusted_score, meta). If AI disabled or skipped, meta explains why.
    """
    meta: dict[str, Any] = {"ai_used": False}
    if not settings.ai_enabled or not settings.openai_api_key:
        meta["reason"] = "ai_disabled_or_no_key"
        return rule_score, meta
    if settings.ai_only_on_ambiguous and not use_ai and not _ambiguous(classification, rule_score):
        meta["reason"] = "not_ambiguous_and_use_ai_false"
        return rule_score, meta
    if classification == "malicious" and rule_score >= 85:
        meta["reason"] = "skip_llm_high_confidence_malicious"
        return rule_score, meta

    try:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url or None,
            timeout=settings.ai_timeout_seconds,
        )
        system = (
            "You are a security assistant. Given user text, reply with JSON only: "
            '{"delta": <integer from -15 to 15>} meaning adjustment to add to rule-based risk 0-100.'
            " Positive means more risky. Be conservative."
        )
        user = json.dumps(
            {"text": sanitized_prompt[:4000], "rule_score": rule_score, "classification": classification},
            ensure_ascii=False,
        )
        resp = await client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0,
            max_tokens=80,
        )
        raw = (resp.choices[0].message.content or "").strip()
        meta["raw_snippet"] = raw[:200]
        delta = 0
        try:
            obj = json.loads(raw)
            delta = int(obj.get("delta", 0))
        except Exception:
            # try to extract JSON object
            start, end = raw.find("{"), raw.rfind("}")
            if start >= 0 and end > start:
                obj = json.loads(raw[start : end + 1])
                delta = int(obj.get("delta", 0))
        clamp = settings.ai_risk_adjustment_clamp
        delta = max(-clamp, min(clamp, delta))
        adjusted = max(0, min(100, rule_score + delta))
        meta["ai_used"] = True
        meta["delta"] = delta
        return adjusted, meta
    except Exception as e:
        logger.warning("optional_ai_failed: %s", e)
        meta["reason"] = "llm_error"
        meta["error"] = str(e)[:200]
        return rule_score, meta
