# A session never stops the servers that run it

Process mistake, 2026-12-15 13:55 (ДОРУЧЕННЯ from PC Service, owner: «це критична проблема»): L: ClaudeDevKit ran
`stop-servers.ps1` then `start-servers.ps1` in one call to load pc-kit 0.1.83 into PC Service. The stop ended the Lead
itself, so the start never ran; the hold file kept L: ClaudeDevKit, L: Prishch and L: Zhratva down about 1.5 h, and the
owner was not told. PC Service ran `start-servers.ps1` at about 15:30 with the owner's yes.

## Cause (reviewer, checked in code)

- `stop-servers.ps1:54-64` leaves the caller's process chain out of the busy check on purpose, so `-CheckOnly` said
  «No busy sessions»; lines 88-90 then `claude stop` every lead session, the caller included.
- `rules/hub.md:47` binds only PC Service to the owner's yes; no rule stops a Lead from running these scripts. The Lead
  also decided a restart of every project's servers alone.

## Fix waiting for the owner's yes (queue item in PROGRESS.md)

A. `stop-servers.ps1`: refuse, even with `-Force`, when the caller is a session it would stop (a background session or
   a `remote-control` server in the caller's process chain); message: ask the owner. Test: a fake caller chain is
   refused.
B. `rules/hub.md:47` (or the project-lead skill): any session other than PC Service never runs these scripts; it asks
   the owner.
Optional: a detached `-Restart` switch (stop then start in a runner not tied to the caller), still behind the owner's yes.

Still open: PC Service (pid 17804 at 15:30) has not picked up `CLAUDE_CODE_AUTO_COMPACT_WINDOW`; it does at its next
start (check: `tools/proc-env.ps1`).

## Owner, 2026-12-15

«лід повинен мати змогу зам робити перезапуск, коли удостовіриться в безпечності цьой дії». So the fix becomes: the
Lead may restart the servers itself once it checked it is safe (no other session busy, its own handoff saved), only
through the detached `-Restart` runner (fix B), which finishes the start after the Lead is stopped; the plain
in-session stop of the caller stays refused (fix A).

Owner «так» 2026-12-15 to: «Записати: Lead сам перезапускає сервери окремим процесом, коли жодна сесія не зайнята? (pc-kit і dev-kit, пряма правка)». Success: fix A and the detached restart (fix B) with tests; the rule says when the Lead may run it (no other session busy, its handoff saved) and that it tells the owner after; then one real restart by the Lead brings every lead back and PC Service shows CLAUDE_CODE_AUTO_COMPACT_WINDOW=100000 (tools/proc-env.ps1). The live restart is the Lead's step after the merge.

## Built (Manager, 2026-12-15)

- Fix A: `plugins/pc-kit/scripts/stop-servers.ps1` + `self-stop-lib.ps1`: refuses, `-Force` included, when a background
  session or a `remote-control` server is in the caller's process chain.
- Fix B: `stop-servers.ps1 -Restart`: busy check (refuses `-Force`), then a runner started through WMI (outside the
  caller's tree) stops (`-Force`) and runs `start-servers.ps1`; log `~/.claude/pc-kit/logs/restart.log`.
- Rule: `plugins/pc-kit/rules/hub.md` (Servers) and `plugins/dev-kit/skills/project-lead/restarts.md`, "Restart the
  servers" (pointer in SKILL.md). pc-kit 0.1.84, dev-kit 0.1.261.
- Tests: `tools/tests/test_no_self_stop.py` (fake claude, temp USERPROFILE). Not tested: the real detached runner
  (Lead's live step after merge).
- Spend: no paid API calls (0 USD).
- Live check: in a real background session the guard finds the session itself. Open for the live run: the WMI-started runner's Ctrl-C helper and server windows (reviewer doubt); check restart.log.
