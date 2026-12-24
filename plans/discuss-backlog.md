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

### 1. After a compact for idleness the session stays paused (approved, build now)

Owner, 2026-12-23 and 2026-12-24: «Так, все вірно ти зрозумів» (the new session is silent until he writes); «коли я сам прошу
скомпактити сесію [...] чекати не треба. А якщо сесія прокисла від бездіяльності [...] відновлювати її тільки тоді, коли робота
дійсно має продовжуватися [...] коли з'являються якісь дані для продовження роботи»; «Мені треба щоб в сесії була інфа про
останню розмову»; «Ок» to clearing the chat only when he writes or data comes; «Ок» to the line and to handing it to work.
Background: [compact-waits-for-owner.md](compact-waits-for-owner.md).

What he gets:

- A compact he asks for goes on at once, as today.
- An idle session (50 min, grown 50K, as today) writes its handoff while its cache is warm and then does nothing. Its chat is not
  cleared: the whole talk stays readable. Its last text is this fixed line, in capitals by his wish (a named exception to
  agent-kit's "Message forms": «капсом бажано, щоб я чітко розумів це»):

  > **Пауза:** НАСТУПНЕ ТВОЄ ПОВІДОМЛЕННЯ ЗАПУСТИТЬ КОМПАКТ (~40 с)

  102 past moves since 2026-12-12: a median of 35 s from the `/clear` to the answer, plus the stop. The build measures the
  new chain and corrects the figure.
- His next message, or new data (a letter from a session, a schedule slot), clears the chat, loads the handoff and is
  answered in the same go. No event, no new start.
- The same for sessions he does not write in: a scheduled one goes on at its next slot, a Lead at its next letter.
- If the clear fails, the message is not lost: it is answered in the old chat.

How (technical, settled by the session):

- Today `Invoke-TaskMove` (`plugins/pc-kit/scripts/watch-servers.ps1:3757`) does stop, `/clear`, load prompt right after the go;
  a Lead has its own path (`plugins/pc-kit/scripts/resume-lib.ps1:148-159`, `start-servers.ps1:146,155`). For an idle move that
  whole step now waits for a held message; a move he asked for keeps today's path.
- A `UserPromptSubmit` hook on a paused session blocks the prompt and keeps its text (and the paths of attached files); the
  Watcher then moves the session with the held text in the load prompt. `Get-GoCarryOver` reads only transcript rows, so it
  must take the text from the hook. `plugins/dev-kit/hooks/autostart-gate.py` already holds messages so.
- Checked: a held message costs nothing. In transcript `5fb9ce54` the four model calls before two held messages sum to exactly the
  session's own token counters after them. That covers a message between sessions and a timer; one from the phone is not
  checked: check the whole chain from the phone in the build (a step for the owner).
- Do not clear in advance: the phone chat then starts at `/clear` and the old talk is gone (his screenshot, 2026-12-24).
- The saved marker blocks mail today (`session_mailbox.py:222`, `sessions.py:2586`): over a long pause a letter must wake the session, not
  lie there. Check too: title marks, a due self-push (it must not start a paid turn in the old chat), a second idle ask to a paused session, a PC restart
  during the pause, and a `/clear` that does not end in 120 s (2026-12-23 18:52, `MOVE-FALLBACK`, cause unknown).

Cost, 2026-12-10 to 2026-12-23: 53 automatic moves; the new session spent a median of 407K units before any message (20.6M in
48 moves), the handoff 189K. In 24 of 46 the cache was cold again when the message came. The net saving is not measured.

With it, the retro sees such waste (owner, 2026-12-20, in the linked file). It missed this one: its sign for moves
(`plugins/rules-kit/scripts/retro_spend.py:65-98`, `fixes.py:860-872`) counts only sessions he never wrote in, and only their first
message; spend-kit's cold restart skips turns he started (`plugins/spend-kit/scripts/spend.py:352,542`). Smallest fix: one sign per move
with the handoff cost, the cost before the first message and the gap to it.

### 2. What a compact must keep, by kind of session (approved, build now)

His doubt, 2026-12-24, to "start with learning sessions only": «Втрата могла бути іще десь, просто не звернули уваги. Обдумай
добре». Checked on 21 past moves (since 2026-12-05): 8 lost something that changed the work. Old -> new transcripts:

| Kind | Lost | Case | In the common template |
|---|---|---|---|
| Learning talk | what was already asked, where he slipped; his weak spots | `9bb257e4` -> `bebcb3c1`; the known Google talk | no |
| Design | an idea put off («decide later») | `32978b0e` -> `fc85facd` | unclear |
| Lead | what was left on on purpose; a cause found by a helper | `5631186d` -> `c044d28b`; `f4dce54e` -> `3d374bba` | no; yes, not followed |
| Manager | a trap in a tmp script; the chat language (2 cases) | `45759a0a` -> `9692704f`; `a171f30a` -> `4235c510` | yes, not followed; no |
| Scheduled | the count of the current week; an open form in a browser tab | `47cc75b3` -> `7ec1aea6`; `0d320e03` -> `328e22f2` | no |

Ordinary «Discuss:» talks: 0 of 5 lost a fact. Never lost: his decisions, open questions, running sessions. In 3 moves his wish was kept
word for word and still not followed: a list does not fix that. Samples per kind are small.

Owner, 2026-12-24: «Ок. І», then «Нічого» (nothing to add), to "give each kind of session its own short list of what to remember after a compact".

- Each list is 1-3 lines, only things a past compact lost (the table). Learning: what was asked, his result on each, his weak spots,
  and the next lesson written before the compact (owner, 2026-12-22: «це гарна ідея»). Design: ideas put off and when to return to them. Lead: what is left on or
  not done on purpose; causes found by helpers. Manager: traps found in helpers' results and scratch scripts, no pointer into a job's tmp
  folder. Scheduled: the counters of the current period; an open form or tab is finished first, or how to open it again is written.
- The chat language goes into the common template, for every kind.
- Where (technical): each kind's list in that kind's own skill file; a project adds or names its own kind (learning sessions) in
  `.claude/dev-kit.md`; one line in step 4 of the handoff skill's "Save" tells the session to read it. Job is another project: its
  part goes through its Lead.

## Dropped

- A task session with its own sub-sessions (an idea of 2026-11-15): dropped by the owner, 2026-12-24 («Ок»). Checked: 16 of 8224
  helper logs were compacted, all coders on 2026-12-23 (16 of that day's 31 coder-type runs), in 42 compacts. All 16 finished, none was relaunched and no loss was
  tied to a compact. Four were sent back with defects reviewers found, more often than the others, but their tasks were
  bigger, so an effect on quality is not ruled out. If quality drops, first split the task into smaller parts between helpers.
- Retro decisions shared across projects (an idea of 2026-11-21): dropped by the owner, 2026-12-24 («Ок»). Checked on the 367
  decisions of 2026-11-24 to 2026-12-24: one real case, a weak one (Python calls without UTF-8: Prishch 2026-12-02, Job
  2026-12-07). Causes in shared plugins already go to the one retro that reviews them.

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
