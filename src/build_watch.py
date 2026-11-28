"""BuildWatch: GitHub Actions failed-build watchdog (one run, one loop).

    build fails -> fetch failed log -> diagnose -> retry once if safe,
    otherwise write a fix suggestion and stop. Fully traced, kill switch.

Usage:
    python3 src/build_watch.py --repo owner/name [--run-id ID] [--mock]

Requires the `gh` CLI logged in for real runs. `--mock` uses the sample
failed log in tests/fixtures/ and makes no network calls.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zhipu_client import diagnose, load_api_key  # noqa: E402

MAX_LOG_CHARS = 12000
RETRY_MIN_CONFIDENCE = 0.7
SECRET_RE = re.compile(
    r"(?i)(token|api[_-]?key|secret|password|passwd|bearer|[\w-]*key)\s*[:=]\s*\S+"
)


def now_iso():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def redact(text):
    return SECRET_RE.sub(lambda m: m.group(0).split(":")[0].split("=")[0] + "=[REDACTED]", text)


class Tracer:
    """Append-only JSONL trace: everything seen, decided, called, got back."""

    def __init__(self, trace_dir, run_id):
        os.makedirs(trace_dir, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.path = os.path.join(trace_dir, "%s-%s.jsonl" % (run_id, stamp))
        self.fh = open(self.path, "a", encoding="utf-8")

    def event(self, kind, **fields):
        rec = {"ts": now_iso(), "event": kind}
        rec.update(fields)
        self.fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        self.fh.flush()
        print("[%s] %s" % (kind, fields.get("detail", "")))

    def close(self):
        self.fh.close()


def kill_switch_engaged():
    if os.environ.get("BUILD_WATCH_STOP") == "1":
        return "env BUILD_WATCH_STOP=1"
    if os.path.exists("STOP"):
        return "STOP file present"
    return None


def run_gh(args, timeout=120):
    """Run a gh command, return (returncode, stdout, stderr)."""
    try:
        proc = subprocess.run(
            ["gh"] + args, capture_output=True, text=True, timeout=timeout
        )
        return proc.returncode, proc.stdout, proc.stderr
    except FileNotFoundError:
        return 127, "", "gh CLI not found"
    except subprocess.TimeoutExpired:
        return 124, "", "gh command timed out"


def latest_failed_run(repo):
    rc, out, err = run_gh(
        ["run", "list", "--repo", repo, "--status", "failure",
         "--limit", "1", "--json", "databaseId,headBranch,conclusion,createdAt"]
    )
    if rc != 0:
        raise RuntimeError("gh run list failed: %s" % (err.strip() or out.strip()))
    runs = json.loads(out or "[]")
    if not runs:
        return None
    return runs[0]


def fetch_failed_log(repo, run_id):
    rc, out, err = run_gh(["run", "view", str(run_id), "--repo", repo, "--log-failed"])
    if rc != 0:
        raise RuntimeError("gh run view --log-failed failed: %s" % (err.strip() or out.strip()))
    return out


def main():
    ap = argparse.ArgumentParser(description="BuildWatch: failed-build watchdog")
    ap.add_argument("--repo", required=True, help="owner/name")
    ap.add_argument("--run-id", default=None, help="specific run to check")
    ap.add_argument("--mock", action="store_true", help="demo mode: sample log, no network")
    ap.add_argument("--trace-dir", default="traces")
    args = ap.parse_args()

    run_label = args.run_id or "latest"
    tracer = Tracer(args.trace_dir, str(run_label))
    tracer.event("started", detail="repo=%s run=%s mock=%s" % (args.repo, run_label, args.mock))

    stop_reason = kill_switch_engaged()
    tracer.event("kill_switch_checked", engaged=bool(stop_reason), detail=stop_reason or "clear")
    if stop_reason:
        tracer.event("finished", action="stopped", detail="kill switch engaged: " + stop_reason)
        tracer.close()
        return 0

    try:
        if args.mock:
            fixture = os.path.join(os.path.dirname(__file__), "..", "tests",
                                   "fixtures", "sample-failed-log.txt")
            with open(fixture, encoding="utf-8") as fh:
                log = fh.read()
            run = {"databaseId": "mock-1", "headBranch": "main", "conclusion": "failure"}
        else:
            run = None
            if args.run_id:
                run = {"databaseId": args.run_id, "headBranch": "?", "conclusion": "failure"}
            else:
                run = latest_failed_run(args.repo)
            if run is None:
                tracer.event("finished", action="none",
                             detail="no failed runs found; nothing to do")
                tracer.close()
                return 0
            log = fetch_failed_log(args.repo, run["databaseId"])
    except RuntimeError as exc:
        tracer.event("error", detail=str(exc))
        tracer.event("finished", action="stopped", detail="could not fetch run/log; see error")
        tracer.close()
        return 0  # stop cleanly: no crash, no guessing

    run_id = str(run["databaseId"])
    tracer.event("run_fetched", run_id=run_id, branch=run.get("headBranch"),
                 conclusion=run.get("conclusion"),
                 detail="failed run %s on %s" % (run_id, run.get("headBranch")))

    kept = log[-MAX_LOG_CHARS:] if len(log) > MAX_LOG_CHARS else log
    n_redact = len(SECRET_RE.findall(kept))
    kept = redact(kept)
    tracer.event("log_fetched", bytes_total=len(log), bytes_kept=len(kept),
                 redactions=n_redact, detail="failed log kept, %d secret-like lines redacted" % n_redact)

    try:
        diag = diagnose(kept, api_key=load_api_key(), mock=args.mock)
    except RuntimeError as exc:
        tracer.event("error", detail=str(exc))
        tracer.event("finished", action="stopped", detail="diagnosis failed; no retry attempted")
        tracer.close()
        return 0

    tracer.event("diagnosis", diagnosis=diag,
                 detail="cause: %s (confidence %.2f)" % (diag.get("cause"), diag.get("confidence", 0)))

    retry = bool(diag.get("fixable") and diag.get("retry_safe")
                 and float(diag.get("confidence", 0)) >= RETRY_MIN_CONFIDENCE)
    if retry:
        if args.mock:
            tracer.event("action", action="retry (mock)",
                         detail="mock mode: would run gh run rerun %s --failed" % run_id)
        else:
            rc, out, err = run_gh(["run", "rerun", run_id, "--repo", args.repo, "--failed"])
            tracer.event("action", action="retry", returncode=rc,
                         detail=("retried failed jobs of run %s" % run_id) if rc == 0
                         else ("rerun failed: %s" % (err.strip() or out.strip())))
        tracer.event("finished", action="retried_once",
                     detail="one retry done; will not retry this run again")
    else:
        suggestion_path = os.path.join(
            args.trace_dir, "suggestion-%s.md" % run_id)
        with open(suggestion_path, "w", encoding="utf-8") as fh:
            fh.write("# Fix suggestion — run %s (%s)\n\n" % (run_id, args.repo))
            fh.write("**Cause:** %s\n\n" % diag.get("cause"))
            fh.write("**Confidence:** %s\n\n" % diag.get("confidence"))
            fh.write("**Suggested fix:** %s\n" % (diag.get("suggested_fix") or "—"))
        tracer.event("action", action="suggest_and_stop",
                     detail="wrote %s; no retry (not safe / not fixable / low confidence)"
                     % suggestion_path)
        tracer.event("finished", action="suggested",
                     detail="stopped after suggestion; human takes it from here")
    tracer.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
