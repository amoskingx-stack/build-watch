# BuildWatch — GitHub Actions failed-build watchdog

A small autonomous agent for the **Developer Workflow** track of Agentware 2026
(Hackathon Raptors, 72h, Nov 27–30 2026). It watches one GitHub Actions build:

**build fails → fetch the failed log → diagnose the cause → retry once if the
fix is safe, otherwise write a fix suggestion and stop.**

One closed loop, fully traced, with a kill switch. It never pushes code, never
edits your repo, and never retries more than once per run.

## Quick start (judge path, under 15 minutes)

```bash
git clone <this repo>
cd build-watch
cp .env.example .env   # fill in ZHIPO_API_KEY, or run with --mock (no key, no cost)
python3 src/build_watch.py --repo <owner>/<repo> --mock   # demo run, no real calls
```

Real run (needs the [`gh` CLI](https://cli.github.com/) logged in, and a
`ZHIPU_API_KEY` for [Zhipu glm-4-flash](https://open.bigmodel.cn/)):

```bash
python3 src/build_watch.py --repo <owner>/<repo>
```

What it does, step by step:

1. Checks the kill switch (`STOP` file in the repo root, or `BUILD_WATCH_STOP=1`).
   If set, it stops immediately and records that in the trace.
2. Finds the latest failed run (`gh run list --status failure`), or uses
   `--run-id <id>` if you give one.
3. Pulls only the failed log (`gh run view <id> --log-failed`), truncates it,
   and redacts anything that looks like a secret before it is stored or sent
   to the model.
4. Asks glm-4-flash for a structured diagnosis:
   `{cause, confidence, fixable, suggested_fix, retry_safe}`.
5. **Retry once** (`gh run rerun <id> --failed`) only when the diagnosis says
   the failure is transient/flaky, the fix is safe, and confidence ≥ 0.7.
   Otherwise it writes the suggestion to `traces/suggestion-<run-id>.md`
   and stops — no retry, no guessing.
6. Writes a JSONL trace of everything it saw, decided, called and got back
   to `traces/<run-id>-<timestamp>.jsonl`.

## Cost

- Zhipu glm-4-flash: free tier is enough for a test run; one diagnosis is a
  single short chat completion. See `AGENT.md` for the exact call.
- `--mock` mode costs nothing and makes no network calls at all.

## Repo layout

| Path | What it is |
|---|---|
| `src/build_watch.py` | The agent: one run, one loop, stdlib only |
| `src/zhipu_client.py` | Minimal Zhipu chat client (+ mock mode) |
| `AGENT.md` | Architecture, tools, permissions, track |
| `SAFETY.md` | Guardrails, kill switch, monitoring, audit trail |
| `tests/` | Trap Pack results + a sample failed log fixture |
| `traces/` | Real run traces (JSONL) and suggestions |
| `.agentware.toml` | Track + one-line pitch |

## Safety in one line

Read-only by default; the only write action is a single `gh run rerun --failed`
on a run the model judged safe to retry. See `SAFETY.md`.
