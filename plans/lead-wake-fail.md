# Defect: the watcher's wake of L: ClaudeDevKit fails

Status: started 2026-12-10 by the Lead (BACKLOG.md defect found by «M: Перевірка скриньки наживо»).

## Item

The watcher's wake of L: ClaudeDevKit failed 27 times («No agent named 'ClaudeDevKit' is reachable», servers.log
2026-12-09), so letters waited 14-44 min; suspected the one-shot sender drops the «L: » prefix
(`plugins/pc-kit/scripts/watch-servers.ps1:227`), not checked. Measurements: docs/features/session-mailbox.md,
«Measured live (2026-12-10)».

## Success criterion

Find the cause in the log (C:/Users/korov/.claude/pc-kit/logs/servers.log) and the code, fix it so a wake reaches a Lead
whose name has the «L: » prefix (and any other name with «: » or non-ASCII letters), with a test marked Bug; check that
the same failure did not hit other leads or sessions. Tick the BACKLOG item.

## Spend line

(keep per `dev-kit:manager`, «Stating the cost of work»)

## Findings (2026-12-10)

- The «L: » prefix is not dropped by the sender. 16 one-shot runs with the exact Send-Wake prompt (fake name
  «L: ClaudeDevKitQ», plain text and the real failed letter 20261209202112-5f75) all passed the full name; the tool
  echoed «L: ClaudeDevKitQ».
- The failure is in the SendMessage tool's name lookup, not in the text: the same item fails and then goes through
  unchanged 2-3 min later (1210150144-0bd8: failed 16:01:49, sent and taken 16:04:05). The Lead was up the whole time
  (no restart, handoff or stop lines; its transcript shows ordinary turns). Only L: ClaudeDevKit fails (33 of 80 sends);
  L: Job 48/0, L: Zhratva 26/0, L: Prishch 14/0. One Cyrillic M: session failed once too.
- The tool's error names 'ClaudeDevKit' without the prefix, while for a missing name it keeps it: the tool resolves a
  live session through another path that drops it; cause inside Claude Code, out of reach. A scheduled session of
  Job also failed to reach L: ClaudeDevKit (messages.md, 2026-12-07).
- Not the cause: one watcher process only; send-to-lead uses its own folder; peer count (10-12) same in fail and success.
- Separate small defect: 2026-12-10T17:32:22 WAKE-FAILED with an empty reason in 0 s (empty result logged as nothing).
- Possible stopgap (not done): on «No agent named ... is reachable» for a target the list shows live, resend after
  ~30 s within the same round budget instead of waiting the confirm window; and log the empty reason as «empty result».

Spend line: subscription only (about 30 haiku one-shots), API 0 USD.

## Lead's checks (2026-12-10)

- Busy or moving: every failure fell while L: ClaudeDevKit was idle between turns (28 idle, 0 busy); sends during its
  busy turns all went through (21). No handoff or restart in the failure windows. Recorded.
- Name clash (Lead's hypothesis): no second session named like ClaudeDevKit in the watcher's session lists of the
  failure rounds; a clash gives the tool's own «N agents are named X» error, not this one. Not supported by the data;
  ListAgents at the failure moments is not recorded, so not fully excluded.
- Done: stopgap retry (WAKE-RETRY, -WakeUnreachableRetrySec 30) and «empty result»; Bug test in
  tools/tests/test_watch_servers_wake.py; pc-kit 0.1.63 routine.
