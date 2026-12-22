"""Command-line interface."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .engine import analyze


def render_text(report) -> str:
    lines = [f"FAILED  {report.title}", f"Category: {report.category}",
             f"Confidence: {report.confidence}", f"Likely cause: {report.likely_cause}",
             f"Next step: {report.next_step}", "Evidence:"]
    if report.evidence:
        lines.extend(f"  line {item.line}: {item.text}" for item in report.evidence)
    else:
        lines.append("  No matching evidence found.")
    return "\n".join(lines)


def _read_log(path: str) -> str:
    return sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8", errors="replace")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="patchsentinel", description="Diagnose CI logs with evidence.")
    sub = parser.add_subparsers(dest="command", required=True)
    command = sub.add_parser("analyze", help="Analyze a CI log file or stdin.")
    command.add_argument("log", help="Path to log file, or '-' for stdin.")
    command.add_argument("--format", choices=("text", "json"), default="text")
    evaluation = sub.add_parser("evaluate", help="Evaluate report quality with Future AGI local metrics.")
    evaluation.add_argument("log", help="Path to log file, or '-' for stdin.")
    args = parser.parse_args(argv)
    try:
        content = _read_log(args.log)
    except OSError as exc:
        print(f"patchsentinel: {exc}", file=sys.stderr)
        return 2
    report = analyze(content)
    if args.command == "evaluate":
        from .futureagi import evaluate_report
        try:
            result = evaluate_report(report)
        except RuntimeError as exc:
            print(f"patchsentinel: {exc}", file=sys.stderr)
            return 2
        print(json.dumps({"category": report.category, "evaluations": result}, indent=2))
        return 0 if all(item is None or item["passed"] for item in result.values()) else 1
    if args.format == "json":
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print(render_text(report))
    return 0 if report.category != "unknown" else 1


if __name__ == "__main__":
    raise SystemExit(main())
