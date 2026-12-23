# PatchSentinel

**CI failure diagnosis and repair intelligence.**

PatchSentinel turns noisy CI output into a concise, evidence-backed diagnosis: what failed, where it failed, likely root cause, and the smallest next action. It is deliberately read-only: it never edits a repository or applies a patch without an explicit human review.

## Why

A failed pipeline often leaves an engineer scanning thousands of lines to find one actionable error. PatchSentinel extracts failure signals, groups repeated symptoms, detects common toolchain/configuration failures, and emits a machine-readable report that an agent or developer can use to plan a repair.

## Current capabilities

- Reads CI logs from a file or standard input.
- Detects common Rust/Cargo, Node/npm, Python, compiler, test and GitHub Actions failures.
- Preserves line numbers and evidence snippets.
- Produces concise human output or JSON for agent workflows.
- Assigns a confidence level and recommends a minimal next step.
- Includes tests and a GitHub Actions CI workflow.
- Provides a browser demo and JSON HTTP API.
- Can inspect repository source context without modifying files.
- Uses Future AGI Agent Learning Kit to evaluate diagnosis reports with local quality checks.

## Quick start

Requires Python 3.11+.

```bash
python -m pip install -e .
python -m patchsentinel analyze ./ci.log
cat ./ci.log | python -m patchsentinel analyze -
python -m patchsentinel analyze ./ci.log --format json
python -m patchsentinel investigate ./ci.log --repo .
python -m patchsentinel serve --host 127.0.0.1 --port 8000
```

The core analyzer has no runtime dependencies. Install optional integrations only when needed. Future AGI evaluation uses the Agent Learning Kit local evaluator:

```bash
python -m pip install -e '.[futureagi]'
python -m patchsentinel evaluate ./ci.log
```

The evaluation uses Future AGI's `agent-learning-kit==0.3.8` local evaluator. The built-in checks run locally and do not require API credentials. For optional OpenAI-assisted explanations, install `python -m pip install -e '.[ai]'` and configure `OPENAI_API_KEY`; otherwise the deterministic analyzer remains available.

## Example

Input:

```text
error[E0432]: unresolved import `crate::store`
 --> src/main.rs:4:5
  |
4 | use crate::store::Cache;
  |     ^^^^^^^^^^^^^^^^^^^ no `store` in the root
error: could not compile `app` due to previous error
```

Output (abbreviated):

```text
FAILED  Rust compilation
Confidence: high
Evidence: line 1 — error[E0432]: unresolved import ...
Likely cause: A Rust module or symbol is missing, private, or imported from the wrong path.
Next step: Check the module declaration and visibility, then verify the import path.
```

## Design principles

1. **Evidence before advice.** Every diagnosis points to source log lines.
2. **Minimal repairs.** Suggest the smallest plausible next action, not speculative rewrites.
3. **Human approval.** No automatic commits, patches, or deployments.
4. **Composable output.** JSON output is stable enough to feed an evaluation or agent layer.

## Roadmap

- [x] Dependency-free log ingestion and diagnosis
- [x] Human and JSON reports
- [x] Evidence line references
- [x] Repository-aware source context and safe repair plans
- [x] Regression tests and CI
- [x] Future AGI local evaluation integration (no API credentials required)
- [ ] Repository-aware context and patch validation
- [ ] Before/after CI evaluation

## Development

```bash
python -m unittest discover -s tests -v
python -m patchsentinel analyze tests/fixtures/rust_missing_module.log
```

## Safety

PatchSentinel analyzes logs as untrusted data. It does not execute commands found in logs, access repository secrets, apply patches, or make network requests.
