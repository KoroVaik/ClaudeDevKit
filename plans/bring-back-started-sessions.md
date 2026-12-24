# A session PC Service started for the owner comes back after Claude closes it

Status: built 2026-12-24, waits for the merge.

Owner's words, 2026-12-24, passed by PC Service: «Ідеї знову потухли. Що ти можеш вже нарешті це пофіксити?»

## Cause (checked by the Lead)

- `~/.claude/daemon.log`, 2026-12-24T13:40:50Z: `bg: low memory persists after shedding non-pinned - retiring pinned settled
  workers as a last resort`, then `bg retire 29ca2aad: idle-prompt, idle 13m [low memory, pinned]`. Five other idle sessions went with it.
- `Invoke-TaskHeal` (`plugins/pc-kit/scripts/watch-servers.ps1`) brings back only leads and active registry records. The other
  closed leads and task sessions were spawned again at 13:43Z; «Ідеї» is in no registry and stayed closed until 15:20:13Z,
  when something spawned it (not checked what; probably PC Service on the owner's message).
- The same happened at 02:25-02:26Z: spawned with 691 MB free, closed again after 1 minute. The first close (01:37Z, idle 8 h, no pin)
  was fixed by pinning in pc-kit 0.1.104 (`git show cb6ab03b^:plans/pin-started-sessions.md`, «Known limit» names this gap).

## Success

- A session that `start-session.ps1` started, and that Claude closed by itself (low memory or idle), is back without the owner
  doing anything, with the same conversation and its line on the phone. «Ідеї» (29ca2aad), started before this fix, is covered too.
- A session closed on purpose (`claude stop`, `claude rm`, archived, the owner's full stop «вимкни все», `stop-servers.ps1`) stays closed.
- With memory still low there is no loop of respawn and close: it is tried again once memory allows, not given up for good.
- The owner's own sessions, started by himself, stay untouched.
- A test covers these cases and fails on the old code. The feature doc says it
  (`docs/features/start-leads-at-logon-and-heal-them.md`, «A session PC Service starts for you stays open while it waits»).

## Look at first

- Whether Claude Code has a setting that stops the low-memory close of pinned sessions, or changes its threshold: read-only
  (docs, the program's strings). If it has a safe one, say it in the report; do not change the owner's settings.
- How a session that already runs gets into the list of sessions to bring back (needed for «Ідеї» now).

## Bounds

- Do not stop, restart or respawn live sessions, leads or the PC's servers; test with stubs and temporary folders.

## Grown scope (the Lead, 2026-12-24; owner: «Все частіше бачу, що сесії відпадають. Потрібно детально це проінвестигейтити і пофіксити»)

- Facts: «Scheduled: Вакансії» (47cc75b3) closed `[low memory, pinned]` 12-20 21:07Z, 12-24 02:25Z and 13:40Z, down until its next slot. Low-memory closes:
  12-20: 5, 12-21: 4, 12-24: 13. The Prishch Unity editor started at 02:24:35Z; two idle import workers hold ~2.5 GB each. RAM 32 GB, 1.7-2.0 GB free at 16:27.
- Bring back also scheduled sessions, tasks and leads; one per round, only with 1536 MB free; leads and the owner's talks first; log the largest memory users.
- Proof (the Lead agreed): no process comes back; state `stopped` only with a `bg retire` line after the last `bg spawned`.
- Report only: can the Watcher free something of ours before the floor. PC logger overflow: fixed in MyPC be0c8db, needs `pc-logger-setup.ps1 -Restart`.
- No setting stops or moves the low-memory close (docs, changelog, program strings).

## Result

- Built as the grown scope says; a waiting session's `gone` line is held back from its Lead, who would end it for good.
- Closing finished sessions of ours before the floor: not worth it (frees about 0.1-0.35 GB; the drops are 2-4 GB in minutes, and at 02:25Z closing five sessions
  was not enough). Two idle Unity import workers of Prishch hold about 4.8 GB: L: Prishch's question on standby workers is the useful lever.
- Not checked live: whether a respawn makes a session archived by `claude stop` active again in the app; whether 1536 MB leaves enough margin.

Spend: ~1% of the weekly limit, estimate; API: 0 USD
