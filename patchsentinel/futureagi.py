"""Optional Future AGI evaluation integration.

Uses the Agent Learning Kit's local evaluator. No Future AGI credentials or
network calls are needed for this deterministic quality gate.
"""

from __future__ import annotations

from .engine import Diagnosis


def evaluate_report(report: Diagnosis) -> dict:
    try:
        from fi.alk.evals import evaluate
    except ImportError as exc:
        raise RuntimeError(
            "Future AGI evaluation support is optional. Install with: "
            "python -m pip install -e '.[futureagi]'"
        ) from exc

    rendered = "\n".join([
        report.title,
        report.category,
        report.confidence,
        report.likely_cause,
        report.next_step,
        *[f"line {item.line}: {item.text}" for item in report.evidence],
    ])
    # Local string metrics run inside the process and require no API key.
    checks = {
        "has_actionable_next_step": evaluate(
            "contains", output=rendered, keyword="Next step:"
        ),
        "has_evidence_section": evaluate(
            "contains", output=rendered, keyword="line "
        ) if report.evidence else None,
    }
    return {
        name: None if result is None else {
            "passed": bool(result.passed),
            "score": getattr(result, "score", None),
            "reason": getattr(result, "reason", None),
        }
        for name, result in checks.items()
    }
