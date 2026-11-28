# AGENT.md — BuildWatch

## Track

Developer Workflow (Agentware 2026, Hackathon Raptors).

## Job

One job, done unattended: when a GitHub Actions build fails, find out why,
retry once if that is safe, otherwise leave a concrete fix suggestion and stop.

## Architecture

Single Python process, standard library only, no framework. One invocation =
one run = one closed loop. No daemon, no background state — every decision is
re-derivable from the trace file it leaves behind.

```
trigger: latest failed run (or --run-id)
  → kill-switch check (STOP file / BUILD_WATCH_STOP=1)
  → gh run list --status failure          (read)
  → gh run view <id> --log-failed        (read, truncated + redacted)
  → glm-4-flash diagnosis (JSON)         (one chat completion)
  → decision: retry once / suggest + stop
  → gh run rerun <id> --failed           (write, at most once, only if safe)
  → JSONL trace + suggestion file
```

## Tools

| Tool | Used for | Permission |
|---|---|---|
| `gh` CLI | list runs, read failed logs, rerun failed jobs | read runs + logs; rerun is the only write |
| Zhipu glm-4-flash (`open.bigmodel.cn`) | structured diagnosis of the failure | one chat completion per run |
| Local filesystem | traces + suggestion files | write to `traces/` only |

## Model

Zhipu **glm-4-flash**, called with `response_format: {"type": "json_object"}`.
Prompt asks for exactly: `cause`, `confidence` (0–1), `fixable` (bool),
`suggested_fix` (string), `retry_safe` (bool). If the key is missing, the
agent runs in `--mock` mode with a canned diagnosis so a judge can still run
the whole loop for free.

## Permissions, scoped to the job

- Never pushes code, never edits the repo, never opens PRs or issues.
- Never sends messages to real people.
- Never retries more than once per run, never reruns a run that already
  succeeded, never reruns the full run — only `--failed` jobs.
- Never stores a secret: log lines matching token/key patterns are redacted
  before they reach the trace or the model.

## Known limits

- Needs `gh` logged in and a repo the token can read; otherwise it stops
  cleanly with a trace event instead of crashing.
- Diagnosis quality depends on the log: a log that only says "failed" with no
  failing step yields low confidence, and low confidence means suggest-and-stop.
- Retry only helps transient/flaky failures (network, runner, timeout). A real
  code error is never "fixed" by retrying — the agent says so and stops.
