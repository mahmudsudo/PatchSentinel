"""Deterministic, evidence-backed CI log analysis."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import re
from typing import Iterable


@dataclass(frozen=True)
class Evidence:
    line: int
    text: str


@dataclass(frozen=True)
class Diagnosis:
    category: str
    title: str
    confidence: str
    likely_cause: str
    next_step: str
    evidence: list[Evidence]

    def to_dict(self) -> dict:
        result = asdict(self)
        result["evidence"] = [asdict(item) for item in self.evidence]
        return result


@dataclass(frozen=True)
class Rule:
    category: str
    title: str
    confidence: str
    cause: str
    next_step: str
    patterns: tuple[str, ...]


RULES: tuple[Rule, ...] = (
    Rule("rust.compile", "Rust compilation", "high",
         "A Rust symbol, module, type, or dependency could not be resolved or compiled.",
         "Start at the first rustc error; check the referenced module, symbol visibility, type and dependency declarations.",
         (r"error\[E\d+\]", r"could not compile .+ due to previous error", r"failed to resolve:")),
    Rule("rust.test", "Rust test failure", "high",
         "A Rust test assertion or test process failed.",
         "Inspect the first failing test and its assertion output; reproduce it with cargo test <test-name> -- --nocapture.",
         (r"test .+ \.\.\. FAILED", r"assertion .+ failed", r"failures:", r"test result: FAILED")),
    Rule("node.install", "Node dependency installation", "high",
         "The package manager could not resolve or install the declared dependency graph.",
         "Inspect the first npm/pnpm/yarn error and verify package.json, lockfile and runtime compatibility.",
         (r"npm ERR!", r"ERR_PNPM_", r"error Couldn't resolve", r"Invalid Version:")),
    Rule("node.build", "Node build or typecheck", "medium",
         "The JavaScript/TypeScript build or typecheck failed.",
         "Fix the earliest TypeScript/compiler diagnostic before addressing downstream bundler errors.",
         (r"TS\d{4}:", r"vite build failed", r"Module not found:", r"Cannot find module")),
    Rule("python.import", "Python import or dependency", "high",
         "A Python module is missing or unavailable in the active environment.",
         "Verify the dependency is declared and installed in the same environment used by CI.",
         (r"ModuleNotFoundError:", r"ImportError:")),
    Rule("python.test", "Python test failure", "high",
         "A Python test failed or raised an uncaught exception.",
         "Inspect the first failing test and traceback; reproduce it with the same Python version and dependencies as CI.",
         (r"FAILED \[", r"AssertionError", r"Ran \d+ tests? in", r"FAILED \(failures=")),
    Rule("compiler.missing", "Missing compiler or build tool", "high",
         "A required compiler, linker, or build executable is unavailable.",
         "Install the required toolchain in CI and verify it is on PATH before the build step.",
         (r"linker .+ not found", r"command not found: (?:cc|gcc|clang|make)", r"Unable to find vcvarsall")),
    Rule("github.actions", "GitHub Actions configuration", "medium",
         "A workflow step, action input, or workflow configuration appears invalid.",
         "Check the first failing workflow step, action version, required inputs and job permissions.",
         (r"##\[error\].+", r"Error: Unable to locate executable file", r"Invalid workflow file")),
    Rule("network", "Network or service dependency", "medium",
         "CI could not reach a remote service or dependency registry.",
         "Check service availability, DNS, credentials and retry behavior; avoid printing secrets in logs.",
         (r"ECONNREFUSED", r"ETIMEDOUT", r"Temporary failure in name resolution", r"connection timed out")),
)


def _matching_rule(lines: list[str]) -> tuple[Rule, list[Evidence]] | None:
    matches: list[tuple[int, int, Rule, Evidence]] = []
    for rule_index, rule in enumerate(RULES):
        for line_no, line in enumerate(lines, start=1):
            if any(re.search(pattern, line, re.IGNORECASE) for pattern in rule.patterns):
                matches.append((line_no, rule_index, rule, Evidence(line_no, line.strip()[:300])))
    if not matches:
        return None
    # Prefer the earliest signal; rule order is a deterministic tie-breaker.
    first_line = min(item[0] for item in matches)
    selected = next(item for item in matches if item[0] == first_line)
    rule = selected[2]
    evidence = []
    seen = set()
    for line_no, _, candidate, item in matches:
        if candidate.category == rule.category and line_no not in seen:
            evidence.append(item)
            seen.add(line_no)
        if len(evidence) == 4:
            break
    return rule, evidence


def analyze(log: str) -> Diagnosis:
    lines = log.splitlines()
    found = _matching_rule(lines)
    if found is None:
        evidence = [Evidence(i, line.strip()[:300]) for i, line in enumerate(lines, 1)
                    if re.search(r"(?i)\b(fatal|failed|failure|error|exception)\b", line)][:4]
        if not evidence:
            evidence = [Evidence(1, lines[0][:300])] if lines else []
        return Diagnosis(
            "unknown", "Unclassified CI failure", "low",
            "The log does not contain a recognised failure signature.",
            "Inspect the final failing step and add a focused rule only after confirming the root cause.",
            evidence,
        )
    rule, evidence = found
    return Diagnosis(rule.category, rule.title, rule.confidence, rule.cause, rule.next_step, evidence)


def analyze_many(logs: Iterable[str]) -> list[Diagnosis]:
    return [analyze(log) for log in logs]
