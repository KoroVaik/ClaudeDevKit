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

## What the look at the live checks found (2026-12-23, read-only; not decisions)

Numbers are the order of the items in `BACKLOG.md`; ids are transcripts, their times UTC.

- Settled, may be closed: 4 (Zhratva's profile has the list since 2026-11-23, commit `21fefe58`, 4 refusals), 8 (judge batches
  of 63, 13 and 14 shell calls with 0 failed: `6e0c473f`, `22f5036a`), 13's main part (one «**Злито:**» line in a live talk,
  `867ed2f4` 2026-12-23 17:54; its three doubts gave no new sign), 20 (`383025ce` 2026-12-18 22:03), 21 (one case of each mark;
  the `(Z)` wait lasted only 2 min).
- Broken, an agent can fix: 12 (of 34 helper waits over a minute 10 were within 2 times, 23 were said too long), 18 («Беру айтем»
  comes before the fix, 5 of 5, but the reminder still fires 3-7 s after it), 9 in part (a forced move at 37 s works, but both
  on 2026-12-23 fell back; one `/clear` did not end in 120 s, the new chat came about 2 min later; cause unknown).
- An agent can finish with no owner: 10 (`(!?)`, a throwaway session), 14 (picks against the owner's corrections), 15 (read the
  39 refusals), 19 (one popup screenshot), 26 in part (unsure).
- Waits for an event: 5 (a PC break over 4 h), 6 (a reboot with no stop on), 7 (a limit stop), 16 (repeat push), 17 (a change of kind), 22 (a
  Claude error), 25 (a logon), 26 (his «вимкни все»), 27 (Sunday 2026-12-27, 12:00), 3 (an expired sign-in), 2 (a real ask).
- Needs a costly or owner step: 1 (a Unity run in Prishch), 11 (a button question answered on his phone).

### Open on point 1: what the paused chat shows

Owner, 2026-12-24: «Мені треба щоб в сесії була інфа про останню розмову. Чи моюна частково запустити сесію і потім повністю
коли я щось напишу?» So the mark «(1)» alone is not enough. Proposed: the old session, still warm, ends its handoff turn with a
short message (what the talk was about, the open question in full); a partial start is not needed. Holds only if the chat keeps
the text from before the `/clear`: he is asked to look at a session moved at 02:42 («Discuss: Навчальна гра»).

His look, 2026-12-24: «Ні» with a phone screenshot: the chat starts at `/clear`, the talk before it is gone. So the message
before the `/clear` would be lost, and the design in "How" above (clear at once, pause after) shows an empty chat.

Settled by the session from his words (told to him, 2026-12-24); it replaces the first three points of "How": do not clear until there is something to go on with. The warm session writes the handoff and
stays as it is, chat whole, no turn. His next message or new data is stopped by a `UserPromptSubmit` hook with no model call
(works live for messages between sessions and timers: `claude-facts.md`, "A `UserPromptSubmit` hook can block a timer's
turn"), then the forced-move path runs: `/clear`, load the handoff, the held message verbatim (`Get-GoCarryOver` reads only
transcript rows, so it must take the held text from the hook; also attached files). The price: the first answer comes later by the time of the move.

Owner, 2026-12-24: «Ок» to clearing the chat only when he writes or new data comes, after the chain was told to him: the hook
holds his message, the Watcher clears the chat and starts the session with the summary and his message word for word; if the
clear fails, the message is not lost and is answered in the old chat. Check the whole chain from the phone in the build.
The talk on what a compact keeps (a list for learning sessions first) waits until this point is done: «Давай по черзі вирішувать проблеми».

Checked 2026-12-24 at his question: a message held by the hook reads and writes no cache. In `5fb9ce54` the four model calls before two
held messages sum to exactly the session's own token counters after them (235576 read, 42209 written).

Automatic sessions (told to him, 2026-12-24): the same, woken by their event. A scheduled one clears at its next slot's wake, a
Lead at its next letter; with no event there is no new start.

Owner, 2026-12-24: «Коли сесія створить файл контексту і чекатиме на те щоб я написав, то вона має вказать що наступне моє
повідомлення запустить компакт, капсом бажано, щоб я чітко розумів це». The last text of the handoff turn is one fixed line; his wish
for capitals is a named exception to agent-kit's "no ALL CAPS in a fixed line" ("Message forms"):

> **Пауза:** НАСТУПНЕ ТВОЄ ПОВІДОМЛЕННЯ ЗАПУСТИТЬ КОМПАКТ (~40 с)

The time in brackets is his wish (2026-12-24: «вкажи в дужках просто час приблизно»): 102 past moves since 2026-12-12 took a
median of 35 s from the `/clear` to the answer (most 15-80 s), plus the stop. The build measures the new chain and corrects it.
