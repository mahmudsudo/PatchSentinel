# Future AGI Hacks — Submission Pack

## Project
**PatchSentinel — Evidence-backed CI failure diagnosis**

One-line: Turn noisy CI logs into explainable root-cause reports and minimal repair steps, with report-quality checks powered by Future AGI.

- Track: Future AGI Hacks
- Repository: https://github.com/mahmudsudo/PatchSentinel
- Demo: https://patchsentinel.onrender.com
- Integration: Future AGI Agent Learning Kit evaluation SDK

## What it does
PatchSentinel accepts compiler, test-runner and CI logs, identifies the earliest recognised failure signature, cites exact source log lines, and returns a likely cause plus a practical next step. It can inspect referenced repository files and produce a read-only repair plan. It never executes commands or edits source files.

The web API runs Future AGI evaluations on each report:
- has_actionable_next_step
- has_evidence_section

The CLI also supports: python -m patchsentinel evaluate <log>.

## Demo sequence
1. Open the live demo.
2. Load the Rust unresolved-import sample.
3. Run analysis and show the diagnosis, confidence, exact evidence lines and next step.
4. Opt in to AI reasoning with a redacted log, show the refined diagnosis, then show Future AGI evaluation results and why each check passed.
5. Load the npm invalid-version sample and show a different failure category.
6. Explain the read-only boundary: no command execution, automatic patching or secret access.

## X post draft
CI logs tell you that something failed. They rarely tell you what to fix first.

I built PatchSentinel to turn noisy build output into evidence-backed diagnoses: root cause, exact log lines, confidence and a minimal next step.

An optional redaction-first reasoning agent can refine the diagnosis when the user opts in. Future AGI evaluates whether each final report is actionable and evidence-backed.

Demo: https://patchsentinel.onrender.com
Code: https://github.com/mahmudsudo/PatchSentinel

@FutureAGI #FutureAGIHacks

## 3-minute video outline
0:00–0:25 — Problem: a failed pipeline can dump thousands of lines on an engineer. The real problem is finding the first actionable failure without guessing.

0:25–0:55 — Product: introduce PatchSentinel. Paste a CI log, get a failure category, confidence, likely cause, exact evidence and the next action.

0:55–1:40 — Live demo: use the Rust unresolved-import fixture. Show cited line numbers and recommendation. Then load the npm invalid-version fixture.

1:40–2:15 — Future AGI: show the evaluation panel. Explain that Future AGI checks whether the report includes an actionable next step and supporting evidence. The same evaluation is available through the CLI.

2:15–2:40 — Safety: explain deterministic log analysis, repository-aware read-only context, bounded evidence and no automatic command execution or patching.

2:40–3:00 — Close: identify engineers, platform teams and coding agents as users. Show repository and live demo links.

## Submission checklist
- [x] Public source repository
- [x] Live web demo
- [x] Future AGI SDK integrated into web and CLI evaluation
- [ ] Publish X post and add its URL to HackQuest
- [ ] Record and upload the 3-minute video
- [ ] Paste repository, demo, X and video links into HackQuest

Do not claim automatic repair or patch application; the product produces a human-reviewable repair plan only.
