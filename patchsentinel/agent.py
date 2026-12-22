"""Optional LLM-assisted CI diagnosis with strict evidence preservation."""

from __future__ import annotations

from dataclasses import replace
import json
import os
import re

from .engine import Diagnosis, analyze

_SECRET_ASSIGNMENT = re.compile(
    r"(?i)(\b(?:api[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret|"
    r"password|passwd|secret|private[_-]?key|authorization)\b\s*[:=]\s*)([^\s,;]+)"
)
_BEARER = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+")
_GITHUB_TOKEN = re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")
_OPENAI_TOKEN = re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")
_AWS_KEY = re.compile(r"\bAKIA[0-9A-Z]{16}\b")
_PRIVATE_KEY_BLOCK = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----",
    re.DOTALL,
)
_HEX_PRIVATE_KEY = re.compile(r"(?i)\b0x[a-f0-9]{64}\b")

ALLOWED_CATEGORIES = {
    "rust.compile", "rust.test", "node.install", "node.build",
    "python.import", "python.test", "compiler.missing",
    "github.actions", "network", "unknown",
}
ALLOWED_CONFIDENCE = {"low", "medium", "high"}


def redact_secrets(log: str) -> str:
    """Redact common credentials before analysis or optional model submission."""
    value = _PRIVATE_KEY_BLOCK.sub("[REDACTED PRIVATE KEY BLOCK]", log)
    value = _BEARER.sub("Bearer [REDACTED]", value)
    value = _SECRET_ASSIGNMENT.sub(r"\1[REDACTED]", value)
    value = _GITHUB_TOKEN.sub("[REDACTED GITHUB TOKEN]", value)
    value = _OPENAI_TOKEN.sub("[REDACTED API TOKEN]", value)
    value = _AWS_KEY.sub("[REDACTED AWS KEY]", value)
    return _HEX_PRIVATE_KEY.sub("0x[REDACTED]", value)


def analyze_with_agent(log: str, use_ai: bool = False) -> tuple[Diagnosis, str]:
    """Analyze a redacted log; optionally ask a model to refine the explanation.

    The model cannot change or invent evidence. Evidence always comes from the
    deterministic analyzer and is validated against the redacted input.
    """
    safe_log = redact_secrets(log)
    base = analyze(safe_log)
    if not use_ai:
        return base, "deterministic"
    if not os.getenv("OPENAI_API_KEY"):
        return base, "deterministic (AI key not configured)"

    try:
        from openai import OpenAI

        client = OpenAI()
        prompt = {
            "known_diagnosis": base.to_dict(),
            "ci_log": safe_log[:50_000],
            "allowed_categories": sorted(ALLOWED_CATEGORIES),
            "allowed_confidence": sorted(ALLOWED_CONFIDENCE),
        }
        response = client.responses.create(
            model=os.getenv("OPENAI_MODEL", "gpt-6.1-sol"),
            instructions=(
                "You are PatchSentinel, a cautious CI failure diagnosis agent. "
                "Use only the supplied redacted CI log and deterministic diagnosis. "
                "Return one JSON object with title, category, confidence, likely_cause, "
                "next_step. Choose category and confidence only from the supplied lists. "
                "Do not invent file paths, line numbers, commands that were run, or facts. "
                "Keep the next step minimal and safe. Never suggest printing secrets."
            ),
            input=json.dumps(prompt, ensure_ascii=False),
            text={
                "format": {
                    "type": "json_schema",
                    "name": "patchsentinel_diagnosis",
                    "strict": True,
                    "schema": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {
                            "title": {"type": "string", "maxLength": 120},
                            "category": {"type": "string", "enum": sorted(ALLOWED_CATEGORIES)},
                            "confidence": {"type": "string", "enum": sorted(ALLOWED_CONFIDENCE)},
                            "likely_cause": {"type": "string", "maxLength": 600},
                            "next_step": {"type": "string", "maxLength": 600},
                        },
                        "required": ["title", "category", "confidence", "likely_cause", "next_step"],
                    },
                },
            },
            max_output_tokens=350,
        )
        result = json.loads(response.output_text)
        category = result.get("category")
        confidence = result.get("confidence")
        if category not in ALLOWED_CATEGORIES or confidence not in ALLOWED_CONFIDENCE:
            return base, "deterministic (AI response rejected)"
        title = str(result.get("title", base.title)).strip()[:120] or base.title
        cause = str(result.get("likely_cause", base.likely_cause)).strip()[:600] or base.likely_cause
        next_step = str(result.get("next_step", base.next_step)).strip()[:600] or base.next_step
        return replace(
            base,
            category=category,
            title=title,
            confidence=confidence,
            likely_cause=cause,
            next_step=next_step,
        ), "openai-responses"
    except Exception:
        # The deterministic result is always available; model outages never block diagnosis.
        return base, "deterministic (AI unavailable)"
