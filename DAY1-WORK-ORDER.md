# Day-1 work order — for the delivery/main agent (2026-11-28)

Amos is at work during the day; he said "看你的了，小熊，加油" (Nov 27 20:50 CST)
and "多学点知识". Build in the background, show him results in the evening.
Do NOT ask him to stay online. One thing per message, short Chinese.

## What this scaffold already is (verified this run)

Local dir: `/home/hatch/workspace/goals/goal/files/agentware-build-watch/`
- README.md, AGENT.md, SAFETY.md, .agentware.toml, .env.example, LICENSE (MIT)
- src/build_watch.py + src/zhipu_client.py (stdlib only, no deps)
- tests/fixtures/sample-failed-log.txt + tests/trap-pack.md (Trap Pack NOT yet fetched)
- traces/ empty (gitkeep)

## Verify before claiming it works

1. `python3 -m py_compile src/build_watch.py src/zhipu_client.py`
2. `cd` into the scaffold dir and run mock mode:
   `python3 src/build_watch.py --repo amoskingx/demo --mock`
   Expect: trace JSONL in traces/ + suggestion file, exit 0, no network.
   (Mock diagnosis says "not fixable / not retry_safe", so it suggests and stops —
   that is the correct behaviour for a code error.)

## Still to do (in order)

1. **Fetch the Trap Pack** — kickoff email from Agentware Event Team
   (amoskingx@gmail.com, Nov 27 18:01 UTC) "Get the Trap Pack" link, or Discord
   #announcements. Put files in tests/trap-pack/, fill tests/trap-pack.md.
2. **Create the public GitHub repo** (new account, per his 2026-11-21 rule: all
   GitHub-run code goes through Muse), push this scaffold, MIT license.
   Repo must be public by submission; no secrets committed.
3. **Real test run**: point it at a repo with a genuinely failed Actions run
   (e.g. trigger a failing build in the new repo itself), run with the real
   Zhipu key via the secure connection (never paste the key in chat), check
   the trace + suggestion, then a transient-failure case to prove the retry path.
4. **Demo video (≤3 min)**: one full unattended run, trigger → result. Record
   late, once the loop works end-to-end (planned Nov 29 evening per the plan).
5. **Submit before code freeze: Nov 30 18:00 UTC = Dec 1 02:00 CST.**
   Submission needs: project name, team (solo: Amos), track (Developer
   Workflow), public repo, demo video ≤3 min, partner opt-ins.
6. **Open check — Treg credits**: kickoff email says "Nov 28 Last day to opt in
   for Treg credits". What they are / whether to opt in is UNVERIFIED — check
   Discord #announcements or the submission form today, do not claim a value.

## Dates (verified against agentwarehack.com/llms.txt + kickoff email)

- Kickoff: Nov 27 18:00 UTC = Nov 28 02:00 CST (already started, ~4.5h in at 06:36 CST)
- Code freeze / submissions due: Nov 30 18:00 UTC = Dec 1 02:00 CST
- Near Miss write-ups close: Dec 7 18:00 UTC; winners announced Dec 11
- Scoring: Autonomy 30%, Usefulness 25%, Reliability 20%, Engineering 15%,
  Demo 10%; safety bonus +4 (guardrails, live monitoring, kill switch, audit trail)
- Prizes: 1st $800, 2nd $400, 3rd $200, Best Kill Switch $100, Near Miss 3×$100

## Do not

- Write code before kickoff — moot now, kickoff has passed.
- Use pre-existing project code as the entry (rules: all project code written
  in the 72h window; frameworks like LangGraph are fine, an existing agent
  renamed is not). This scaffold was written inside the window.
- Wake Amos for decisions during his shift; batch results for the evening.
