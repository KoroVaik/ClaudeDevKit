# A talk over the whole backlog

Status: the talk runs.

Owner, 2026-12-23 (chat of L: ClaudeDevKit): «Що в беклозі лежить?», then, after the Lead's short list of `BACKLOG.md` (27 items)
and `IDEAS.md` (5 raw ideas): «Запусти Disqus. Будемо обговорювати усе.» («Disqus»: a dictated «Discuss».)

## What to talk over

- `BACKLOG.md`, all 27 items, and `IDEAS.md`, 5 ideas. What he said about them before is in the files each item links to:
  [the compact that waits for his message](compact-waits-for-owner.md) («не зараз», 2026-12-20),
  [the compact by session kind](compact-by-session-kind.md) (an idea, 2026-12-22).
- 23 of the 27 are live checks of built work. Before the talk goes to them, look, read-only, which are already settled by
  what happened since (logs, session transcripts, the store of records), which an agent can check with no owner, and which
  wait for an event (a PC reboot, a limit stop, his «вимкни все»). Do not walk him through 23 checks one by one: he decides only
  what needs him (drop, keep, do now), grouped, in his words.
- The items where his word is needed: the two about the compact; the list of Zhratva's long commands (his yes); the ideas.

## Success

Each item has an outcome he agreed or that needed no word of his: build now, keep and wait for what, or drop. The ones to
build have their points in builder detail, one section per task, so the Lead can start them apart.

## Owner's approval

### 1. After a compact for idleness the session stays paused (build now)

Owner, 2026-12-23: «Так, все вірно ти зрозумів», to "it is time to build it: after an automatic compact the new session is
silent until you write". Then his refinement: «коли я сам прошу скомпактити сесію, то дуже вірогідно, що я відразу і
продовжу роботу. Тобто чекати не треба. А якщо сесія прокисла від бездіяльності і вона компактиться автоматично, тоді
дійсно треба ставити на паузу відновлення сесії. І відновлювати її тільки тоді, коли робота дійсно має продовжуватися
[...] якщо це якась сесія щось чекає, то навіть коли вона скомпактиться, їй немає сенсу відновлюватися, бо вона й далі може
чекати. А має відновитися, коли з'являються якісь дані для продовження роботи.»

- A compact he asks for: the new session starts and goes on at once, as today.
- An automatic compact of an idle session: the new session makes no model call. It loads the handoff and goes on only when
  there is something to go on with: his message, or new data it waits for.
- Task and background: [compact-waits-for-owner.md](compact-waits-for-owner.md).

How (technical, settled by the session; checked 2026-12-23):

- The watcher's move (`plugins/pc-kit/scripts/watch-servers.ps1`, `Invoke-TaskMove`) keeps its `/clear` resume and drops the
  second resume with the load prompt when the move was not asked by the owner. A forced move (his ask) keeps the load prompt.
- A SessionStart hook on source `clear` adds the handoff text as `additionalContext`. Live test (a throwaway haiku session,
  stopped, resumed with `/clear`): the hook got the new session id and the title, no model turn ran, the session sat idle;
  a message from another session then woke it and it answered from the handoff at once. Limit: about 10,000 characters per
  hook command, handoffs go up to 9.9K, so use two hook slots.
- The rekey and the marker clear stay, right after the `/clear` (the marker blocks mail until cleared). The hook runs while
  the marker is still under the old id: match by title or job.
- Leads too: their load prompt also loads the Lead skill and its start steps, so for a Lead the hook text also says to run
  them before the first answer.
- Check in the build: title marks and the self-push over a pause (a due push still wakes the session), the size baseline
  for the next move (`watch-servers.ps1`, about line 2340).
- Not checked: what the phone chat shows after the `/clear`.

Cost, 2026-12-10 to 2026-12-23: 53 automatic moves; the new session spent a median of 407K units before any message
(20.6M in 48 moves), writing the handoff 189K. In 24 of 46 the cache was cold again when the message came. Part of the
20.6M moves into the first answer; the net saving is not measured.

Why the retro missed it: its sign for moves (`plugins/rules-kit/scripts/retro_spend.py:65-98`, `fixes.py:860-872`) counts only
sessions the owner never wrote in, and only their first message; spend-kit's cold restart skips turns the owner started
(`plugins/spend-kit/scripts/spend.py:352,542`). Smallest fix: one sign per move with the handoff cost, the cost before the first message
and the gap to it.
