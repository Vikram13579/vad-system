---
name: vad-security-review
description: >-
  Security review for the vad-system FastAPI WebSocket VAD streaming service.
  Use when the user asks for a security review, vulnerability scan, threat
  model, or /review-security on this project.
---

# VAD System Security Review

## Quick start

1. Read `src/app.py`, `Dockerfile`, and any new dependencies or config.
2. Launch one `security-review` subagent:
   - `readonly: true`
   - `run_in_background: false`
   - `description: "Security Review"`
   - `subagent_type: "security-review"`
3. Use this prompt shape:

```text
Full Repository Path: /Users/vikramadithya/app/vad-system
Diff: <branch changes | uncommitted changes>
Custom Instructions: FastAPI WebSocket VAD service. Focus on: unauthenticated WebSocket abuse, DoS via frame flooding, container hardening, dependency pinning, binding to 0.0.0.0, and information disclosure in errors/logs.
```

Default to `branch changes`. Use `uncommitted changes` only when the user wants local dirty-tree review.

If git is not initialized, review all tracked project files directly using [reference.md](reference.md) instead of the subagent.

## Output format

After the subagent finishes (or after a manual review):

- No issues: one-line status, e.g. "Security review found no issues."
- With findings: compact markdown table sorted by severity (highest first):

| Severity | Location (file:line) | Finding |
|----------|----------------------|---------|

Do not fix findings unless the user asks.

## Project threat model

See [reference.md](reference.md) for service-specific checks (WebSocket, Docker, audio pipeline).

## Retry rules

- Wrong subagent invocation → fix and retry once.
- Other subagent failure → retry once with same prompt.
- Still failing → report the blocker briefly; do not keep retrying.
