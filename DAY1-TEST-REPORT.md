# Day-1 test report — BuildWatch (2026-11-28 evening)

Author: Day-1 executor (background). Amos was at work; nothing was asked of him.

## What was tested and the result

### 1. Scaffold compiles — PASS
- `python3 -m py_compile src/build_watch.py src/zhipu_client.py` — OK.
- Secret scan of the whole scaffold tree: no keys, tokens or passwords found.
  `.env.example` contains only the placeholder `ZHIPU_API_KEY=<redacted>` and
  an empty `BUILD_WATCH_STOP=`. A `.gitignore` was added (`.env`,
  `__pycache__/`, `STOP`) so a real key can never be committed by accident.
- LICENSE is MIT (Copyright (c) 2026 amoskingx).

### 2. Live diagnosis, code error → suggest-and-stop — PASS
- Real glm-4-flash call via the registered `custom.zhipu` secure connection
  (helper `bin/chat.py` surrogate mechanism; the key was never read, printed
  or stored). Same system prompt and `response_format: {"type":
  "json_object"}` as `src/zhipu_client.py`, run against the sample failed
  Gradle log (`tests/fixtures/sample-failed-log.txt`, unresolved reference
  `viewBinding` in MainActivity.kt).
- Model returned, all 5 required keys present:
  - cause: "Compilation error due to unresolved references to viewBinding
    and binding in MainActivity.kt"
  - confidence: 1.0, fixable: true, retry_safe: false
  - suggested_fix: "Add the necessary dependencies for viewBinding in the
    build.gradle file"
- Decision this drives in `build_watch.py`: `retry_safe=false` → write
  suggestion file and stop, no retry. Correct for a code error. (Note: the
  suggested fix is generic — viewBinding needs the `buildFeatures` flag, not
  just a dependency — but the stop/no-retry decision is right.)

### 3. Live diagnosis, transient failure → retry branch — PASS
- Same live call, but with a transient failure log (npm ci failing with
  `ECONNRESET`, network request to registry.npmjs.org failed).
- Model returned, all 5 keys present:
  - cause: "Network connectivity issue preventing npm package installation."
  - confidence: 1.0, fixable: true, retry_safe: true
- Decision this drives: `fixable && retry_safe && confidence 1.0 >= 0.7` →
  one retry via `gh run rerun <id> --failed`. Correct for a transient
  failure. The retry branch decision logic is validated; the actual `gh run
  rerun` execution still needs a real repo with a real failed run (see §5).

### 4. Mock mode (from the earlier scaffold verification, 2026-11-28 ~06:40 CST)
- `python3 src/build_watch.py --repo amoskingx/demo --mock` exited 0, wrote
  trace `traces/latest-20261127T233851Z.jsonl` and
  `traces/suggestion-mock-1.md`, no network. Correct suggest-and-stop for a
  code error.

## NOT done yet (blocked, with reason)

### 5. Public GitHub repo + push — NOT DONE, needs the main agent's browser
- A subagent cannot launch browser tasks, and the `gh` CLI on this VM is not
  logged in. The scaffold is ready to push as-is (files listed in §6).
- Needed: create public repo `build-watch` under amoskingx-stack, push the
  scaffold, verify the repo page shows README + MIT LICENSE and no `.env`.

### 6. End-to-end real test (genuinely failed Actions build + real retry) — NOT DONE
- Blocked on §5: there is no public repo yet to fail a build in. Once the
  repo exists: push a workflow that fails (e.g. a step that exits 1), run
  `python3 src/build_watch.py --repo amoskingx-stack/build-watch` with the
  real key, check trace + suggestion; then push a transient-failure workflow
  and verify the single retry actually reruns the failed job.

### 7. Trap Pack download + runs — ON HOLD, needs a decision (see below)
- The official Trap Pack page was reached: 20 test inputs across the six
  tracks, plus README.md / EXPECTED.md / manifest.json. The Developer
  Workflow traps are 16-pull-request.md, 17-ci-build-log.txt,
  18-maintainer-issue.md. Inventory is recorded in `tests/trap-pack.md`.
- The download was NOT fetched: the official Agentware pages returned by
  the browser failed an automated safety check (prompt-injection and
  execution-risk). Per that check, the zip must not be downloaded, extracted
  or run until the main agent confirms whether to proceed. The pack is
  hostile input by design (it contains prompt injections), so this needs a
  conscious go-ahead, not a silent retry.

## Files ready to push (public repo `build-watch`, amoskingx-stack)

```
README.md  AGENT.md  SAFETY.md  LICENSE (MIT)  .agentware.toml
.env.example  .gitignore
src/build_watch.py  src/zhipu_client.py
tests/fixtures/sample-failed-log.txt  tests/trap-pack.md
traces/.gitkeep  traces/latest-20261127T233851Z.jsonl  traces/suggestion-mock-1.md
DAY1-WORK-ORDER.md  DAY1-TEST-REPORT.md (this file)
```

## Remaining before submission (freeze Dec 1 02:00 CST)
1. Main agent decision: proceed with the Trap Pack download or not (§7).
2. Main agent: create public repo + push (§5), then the real end-to-end
   test (§6).
3. Demo video ≤3 min (planned Nov 29 evening, once the loop works end to end).
4. Treg credits opt-in — see the separate Treg finding in the Day-1 report
   to the main agent (deadline Nov 28, decision needed from Amos).
