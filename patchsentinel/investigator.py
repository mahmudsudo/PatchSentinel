"""Repository-aware investigation and repair planning (read-only)."""

from __future__ import annotations

from pathlib import Path
import re

from .engine import Diagnosis, analyze


LOCATION = re.compile(r"(?P<path>(?:src|app|lib|tests|test)/[\w./-]+\.[\w]+):(?P<line>\d+)(?::(?P<column>\d+))?")
IMPORT = re.compile(r"unresolved import `(?:crate|self|super)::(?P<module>[A-Za-z_][\w]*)")


def _safe_file(root: Path, relative: str) -> Path | None:
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        return None
    return candidate if candidate.is_file() else None


def investigate(log: str, repository: str | Path) -> dict:
    """Analyze log evidence and collect bounded local context without executing code."""
    root = Path(repository).resolve()
    diagnosis: Diagnosis = analyze(log)
    context = []
    seen = set()
    for match in LOCATION.finditer(log):
        relative = match.group("path")
        if relative in seen:
            continue
        seen.add(relative)
        file_path = _safe_file(root, relative)
        if file_path is None:
            continue
        try:
            lines = file_path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        target = int(match.group("line"))
        start, end = max(1, target - 5), min(len(lines), target + 5)
        context.append({
            "path": relative,
            "target_line": target,
            "excerpt_start": start,
            "excerpt": [{"line": n, "text": lines[n - 1]} for n in range(start, end + 1)],
        })

    missing_module = IMPORT.search(log)
    module_check = None
    if missing_module:
        module = missing_module.group("module")
        candidates = [f"src/{module}.rs", f"src/{module}/mod.rs"]
        module_check = {
            "module": module,
            "candidate_paths": candidates,
            "existing_paths": [path for path in candidates if _safe_file(root, path)],
        }

    plan = {
        "goal": "Resolve the earliest evidenced CI failure with the smallest reviewable change.",
        "actions": [diagnosis.next_step],
        "validation": [
            "Apply the proposed change manually after reviewing the relevant source.",
            "Run the narrow failing test or build command.",
            "Run the full CI workflow and compare the original failure signature.",
        ],
        "automatic_changes": False,
    }
    return {
        "diagnosis": diagnosis.to_dict(),
        "repository": str(root),
        "source_context": context,
        "module_check": module_check,
        "repair_plan": plan,
    }
