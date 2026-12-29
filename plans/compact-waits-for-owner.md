# After an automatic compact the new session waits for the owner's message

Owner, 2026-12-20 («Discuss: Здешевлення навчання», project Job, passed to the Lead): «У нас зараз є механізм, який
компактить сесію за 10 хвилин до того, коли кеш прокисне. І стартується нова сесія, тобто скомпакчена. Звісно, тут є
проблема, що стартує нова сесія, вона заново формується, на це тратяться токени, і потім через якийсь час і вона
прокисає. Відповідно, коли я пишу, то заново вивантажується вся сесія в кеш. І це дорого. Це потрібно буде переробити,
на це треба додати work-item dev-кіту, щоб коли автоматичний компакт відбувається, щоб нова сесія не стартувала, а після
clear нічого не відбувалося. І чекалось, поки я щось напишу, і воно після мого написано само підхватить файл з
компакченої сесії, завантажить і відповість на моє повідомлення. Ну це не зараз. Просто ліду додай цей work-item.»

## What the owner gets

After an automatic compact the session does nothing. His first message loads the handoff file and gets its answer in the
same turn.

## From the Job session

- Today's move: [Catch wasted work](../docs/features/catch-wasted-work.md), "Moving by a custom compact". This task
  changes only what happens after `/clear`.
- Measured there on one lesson session (17 transcripts, 2026-12-10 to 2026-12-20): a fresh session starts at 66-76K
  tokens of context, and its first 10 calls cost about 300-900K units (some of it real work).
- Idea, not checked: a SessionStart hook for `clear` adds the handoff text to the context with no model call; the owner's
  first message then loads all of it at once.

## To settle

- A question to the owner that was open before the move stays visible without the new session's turn.
- A message from another session wakes it the same way as the owner's.

## Also: why the retro did not find it

Owner, 2026-12-20 (same talk): «Ми там додали item, retro item, lead devkit, про те, що компакт криво працює. Додай
також, що ретро чомусь не знайшло в цьому ніяких проблем. Також це хай також розгляне.»

Find why the retro reported nothing here (no sign for it, a threshold, or seen and dropped; not checked) and make it see
such waste. What the store of records held, as that session reported it (Job lesson session, 2026-12-10 to 2026-12-20;
units = the store's model weights):

- 16 moves, about 0.5M units each (about 0.1M the handoff, about 0.4M the fresh session before his first message), about
  10% of the session's own cost.
- Session 4490efb4 (2026-12-17): started by a move, 38 calls, 1.7M units, no owner message in it.
- After a pause over an hour the whole context was written again: about 30 rewrites of over 50K tokens.

Also consider that the retro gives more attention to automatic actions: what runs with no message of the owner (compacts
and session moves, wakes by the watcher, scheduled runs, helpers started by a rule). Owner, 2026-12-20 (same talk): «І
уточни там ще, щоб розглянув момент, що ретро має максимум уваги приділяти, не максимум, а більше уваги приділяти до
автоматичних дій, бо я їх не замічаю, відповідно токени витрачаються незамітно.»

## Owner's approval (2026-12-24, from «Discuss: Увесь беклог»)

Owner, 2026-12-23 and 2026-12-24: «Так, все вірно ти зрозумів» (the new session is silent until he writes); «коли я сам прошу
скомпактити сесію [...] чекати не треба. А якщо сесія прокисла від бездіяльності [...] відновлювати її тільки тоді, коли робота
дійсно має продовжуватися [...] коли з'являються якісь дані для продовження роботи»; «Мені треба щоб в сесії була інфа про
останню розмову»; «Ок» to clearing the chat only when he writes or data comes; «Ок» to the line and to handing it to work.
Background: the sections above.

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

Where the approval and the older sections above differ, the approval holds (the chat is not cleared in advance).

## Since the talk (Lead, 2026-12-24)

- pc-kit 0.1.105 (`plans/move-with-shell.md`) changed the same code: `Test-SessionAtRest`, `Get-ShellNote`, `move waits:` after 15
  minutes. A paused session waits for hours by design: it must not raise `move waits:`.
- That release also found one cause of a `/clear` that never ended: a live background command kept the session `busy`.
- Line numbers in the approval are from before it.

## Status

- Built 2026-12-24, handed in to the Lead. Reviewed twice (code, rules); the findings are fixed.
- Switch off if it misbehaves: put a file `compact-pause-off` (any content) into `~/.claude/dev-kit`. New idle sessions then
  move at once as before, and a paused one answers its next message in its old chat. No restart is needed.
- Live on a throwaway session (haiku, own state folder, a Watcher of its own): the pause by the real command, a message of
  another session, a message with an attached file as the user, the move, the answer in the new chat (three moves, the last one
  after the review fixes). In the last one the Watcher cleared the marker before the load prompt came; the message was still given.
- Not tested live: a Lead's move, a message typed on the phone or the desktop, a real phone photo, a `/clear` that fails, the
  message after a failed move (unit tests only, each half apart), the 5-hour push of a paused talk.
- Known limits: a letter that wakes a session comes as its own turn 2-3 minutes later; a skill command typed to a paused session
  arrives as text; a resume after a Claude error or a usage limit does not look at the pause; a move that breaks off after its load prompt gives the
  kept message again only when the same handoff is loaded again (the Lead's `move failed:` line asks for that); a paused session
  whose registry record is ended meanwhile is not moved.
- The first retro run will show the automatic moves of the past days at once (ClaudeDevKit 3, Zhratva 9, Job 15).
- The owner's step after the merge: in a paused session write from the phone a message with a photo. Right: at once
  «**Працює:** компакт (~40 с), потім відповідь на це повідомлення», then an answer that quotes the message and knows the photo.
- Left for the Lead: 7 old `handoff-*.json` markers in `~/.claude/dev-kit` (Zhratva 3, Job 4) from an old bug fixed here; not touched.
- Spend: ~1.8% of the weekly limit, estimate; API: 0 USD
- Riskiest link, proven 2026-12-24 on a throwaway haiku background session (2.1.357), all steps done by hand: a cross-session
  message to the paused session was blocked by the hook with no assistant line in the transcript (0 model calls), its text
  (Cyrillic, line break, quotes) was whole in the hook's input; then stop, `/clear`, stop and a load resume with that text
  answered it in the new context. `/clear` as a resume prompt does not pass `UserPromptSubmit`; the load prompt does, so the
  pause must be lifted before it. Chain: 13 s to the load resume, 20 s to the answer (small context, haiku, no handoff skill).
  Not tested: a message typed by the owner (phone, desktop) and its attached files.

## Build contract (2026-12-24)

- Marker (`handoff*.json`): `handoff save ... --pause` writes `go: false, paused: true, paused_at: <now>, session: <env
  CLAUDE_CODE_SESSION_ID>`. `handoff status` prints `paused <file> <age>`. With no such env, or while the off switch stands,
  `--pause` acts as `--go`. The command's output gives the session the fixed line to end with.
- Off switch: the file `~/.claude/dev-kit/compact-pause-off` (any content). Then `--pause` is `--go` (the move of before this
  task) and a paused session's next message goes through to its old chat, the marker cleared. No restart is needed.
- Waking (`dev_kit pause` helper module `compact_pause.py`): `go: true, go_at: now - 30` (past the 30 s warning wait), `woken: now`,
  `paused` dropped, `paused_at` kept. `handoff go` on a paused marker does the same.
- Hook `autostart-gate.py`, matching the marker by `session` or by the id in its file name:
  - the load prompts (`/continue-work-in-another-context load`, a prompt with `handoff: <file>.md`) always pass and end the pause in
    the marker;
  - during the owner's full stop his own message clears the marker and passes; others follow the stop's rules;
  - off switch on, or the Watcher silent for 10 min or on hold: the marker is cleared, the message passes;
  - `[SELF-PUSH]` and the `MOVE idle` ask: blocked, not kept; a turn the app starts by itself: kept, no wake;
  - all else: kept (`autostart.hold_message`), then woken, then blocked. The same while `woken` is under 5 min old; later the
    message passes with the kept ones and the marker is cleared.
- The kept texts reach the new context by the existing `take_held` (the load prompt's `additionalContext`), found by the session's
  name. So the Watcher carries no text, for a Lead and a task session alike.
- Watcher: only the idle `$MoveLine` says `--pause`; a paused marker is never moved, asked, told as waiting or restarted; a due
  message or schedule slot for a paused session wakes the marker and is sent after the move.
- Attached files: the hook's `prompt` holds only the text. The app saves a phone attachment under `~/.claude/uploads/<session id>/`
  (seen in two owner transcripts of 2026-12-23/24, `inlined_image_paths`), so the hook adds the paths of the files there newer than `paused_at` that no
  kept message names yet. A picture sent from the PC lies in `%LOCALAPPDATA%/Temp/claude/<folder>/<session id>/images/`; the hook copies it to
  `~/.claude/uploads/<session id>/`, since Temp gets cleaned, and names the copy (the picture itself when the copy fails). The one PC picture
  looked at (2026-12-28) was written 15 ms after its message was queued, so it may come after the hook: the load prompt looks for new files once more.
  Not checked live yet, from the phone or from the PC.
- Reminder pushes hold through a pause (Lead, 2026-12-24: the owner approved them apart; a quiet talk's first one comes only after 5 hours):
  the paused session is not woken for its own push, its `self_push.py` waiter only waits. `sessions.py watch` ends the `stale:` line of a
  paused talk session whose self-push wait stands (not `off`, not waiting for another session) with ` | push: <ready text>`,
  `Чекає на тебе: «<session name>» - <question or відповідь> (<N год>)`, under 200 characters. The Lead pushes that text as it is.
- A paused Lead is no relay of a phone push while another live Lead or PC Service can do it. A `stale:` line wakes a paused Lead as new
  data, and it pushes itself (Lead, 2026-12-24: a push opens its sender's chat, so no other session sends it; a way with no model
  turn does not exist, a script's own push is refused).
