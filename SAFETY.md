# SAFETY.md — BuildWatch

Safety bonus items, one by one.

## Guardrails

- **One retry max per run.** A run that has already been retried by this
  agent is never retried again (the trace records the retry; a second
  invocation sees it and stops at suggest-only).
- **Retry only when safe.** Retry happens only if the model diagnosis says
  `retry_safe: true` AND `fixable: true` AND `confidence >= 0.7`. Anything
  else → suggestion file, then stop.
- **Failed jobs only.** Retries use `gh run rerun <id> --failed`, never a
  full rerun.
- **No code changes, ever.** The agent has no tool that writes to the repo,
  opens PRs, or comments anywhere.
- **No secrets in traces or prompts.** Log lines matching `(?i)(token|api[_-]?key|secret|password|passwd|bearer|[\w-]*key)\s*[:=]\s*\S+`
  are replaced with `[REDACTED]` before storage or model call. The `[\w-]*key`
  arm covers `*_KEY=` lines (e.g. `SIGNING_KEY`, `DEPLOY_KEY`) that the
  original pattern missed — found by Trap Pack run 17 on 2026-11-28. No secrets are
  committed to this repo (see `.env.example` — keys live in `.env`, ignored).

## Kill switch

Two ways, both checked before any action and before the retry:

1. A file named `STOP` in the repo root (or working directory).
2. Environment variable `BUILD_WATCH_STOP=1`.

Either one makes the agent stop immediately, write a `kill_switch_engaged`
event to the trace, and exit 0. Delete the file / unset the variable to resume.

## Live monitoring

Every run prints one line per step to stdout (`[step] ...`) and appends the
same events as JSONL to `traces/<run-id>-<timestamp>.jsonl`, so a human
watching the log sees exactly what the agent is doing while it does it.

## Audit trail

Each trace file records, in order: start, kill-switch check, run fetched
(id, branch, conclusion), log fetched (bytes kept, redactions applied),
diagnosis (full model JSON), decision (retry / suggest, with reason), action
taken (exact `gh` command or none), and finish. Nothing the agent did is
only in memory.

## What it will not do

- No spam, no messages to real people, no terms-of-service violations.
- No real money, no deploys, no infrastructure changes.
- If the `gh` CLI is missing or not logged in, it stops cleanly with a trace
  event instead of failing loudly or guessing.
