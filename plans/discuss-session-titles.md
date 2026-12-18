# Discuss: session titles on the phone show what waits (open questions and so on)

Status: talk started 2026-12-17 by the Lead on the owner's ask.

Owner words (2026-12-17, verbatim): «Скажи, а чи важко змінювати назви сесій? Це багато токенів забирає? Наприклад, я хочу бачити в списку сесій на телефоні в назвах, типу в дужках, скільки чи там питання відкрите, чи скільки їх і так далі. Відкрий дискашн, поговоримо про це.»

What the Lead already told him: a title change is one web call that a script makes (no model, so no tokens); the facts are in `plugins/dev-kit/claude-facts.md`, "The app's session title is set once, at the first Remote Control connect" (PUT of the title works and stays). Not checked yet: how often the phone list refreshes a changed title, and whether a title change pushes a notification.

Feature file: write `docs/features/session-titles-show-state.md` once the talk settles what the owner gets.

Owner confirmed (2026-12-17): the title updates itself when a question to him opens or closes, e.g. "L: ClaudeDevKit (2 питання)". He asked to check live first that it works on the phone.
Live test: PUT on this session's own title (`sync-app-titles.py --bridge cse_0118yroCsRhYcNQbrkG9BQxL <title>`), owner watches the phone list: how fast it shows, does it push.
Found (investigator): `sync-app-titles.py` runs only from `start-servers.ps1` and resets a title to the bare name; self-push state knows only "waits / not", no count.
Live test done (2026-12-18): the new title showed in the phone list without a manual refresh; with the Claude app closed a title change raised no notification (owner: «Ні»).
Owner agreed (2026-12-18, as a pilot: «Окей, це буде пілотна спроба»): the count goes to the start of the title, "(2) L: ClaudeDevKit"; with no open question the title is the bare name.
Owner's open point: does the count repeat in pushes? Being checked by a push test: does the phone title a push with the changed app title or with the local name.
Push test done (2026-12-18, screenshot): the phone titles a push with the changed app title, «(2) Discuss: Стан у назва...», cut at the end.

## Owner's approval

Agreed in the talk 2026-12-17/18; state: approved, not built. What the owner gets:
[docs/features/session-titles-show-state.md](../docs/features/session-titles-show-state.md).

Facts checked:
- PUT of the app title works on a running session and shows in the phone list with no manual refresh; no notification.
- It leaves the local name alone (the job's `state.json` `name`, the transcript's `custom-title`), so messages between
  sessions, title prefixes and hooks keep working on the bare name.
- The bridge id is in the job's `state.json`, `bridgeSessionId`. The job folder is not always the first 8 characters of
  the session id (a `/clear` resume changes the id): find the job by `sessionId` or `resumeSessionId`, as `job_states`
  in `plugins/dev-kit/scripts/sessions.py` does.
- `sync-app-titles.py` (pc-kit) resets a title to the bare name at logon or restart.

Build (small, one coder brief):
1. dev-kit, a new script with the PUT inside (the same env overrides for tests as `sync-app-titles.py`; no import from
   pc-kit), called by a Stop and a UserPromptSubmit hook in every session that has a job with a bridge id (PC Service
   has no job, so it gets no count). The wanted title is `(N) <name>` or `<name>`.
2. State: one small file per bridge id with the wanted title and the last title set. The hook writes the wanted title
   and, when it differs from the last one set (no state counts as different), starts a detached sender; the sender
   rereads the wanted title right before the PUT and records it as set only on success. On a failure the sender itself
   tries again a few times with growing pauses, rereading the login token and the wanted title each time, then ends
   silently; the next reply retries. The hooks print nothing, so the session pays no tokens.
3. One shared count function, used by `self_push.question_of` too, so both read the same block: numbered items of the
   question block; a block with text but no number is 1; the topic form «Питання: <тема>» counts all its items; a
   request to act («Чекаю на тебе:», «Зроби:», «Тест пушу:») is 1. A forced line (`unchanged_line.is_forced`), a push
   line and a news line are checked first and keep the count. The English titles («Questions:», «Recommend agreeing:»)
   count too, in the new function only, not in the Lead's constants.
4. For a Lead the count is every question that waits: its window plus the N of the line «і ще N питань» under it (the
   owner asked «скільки їх»).
5. When it changes (owner's yes, 2026-12-18: in doubt the count stays). A reply with questions sets N. The owner's bare
   answer (a yes or no word, «+», «-», numbers) sets 0 at once in a talk; a Lead waits for its reply. After any other
   owner message a reply with no question sets 0 only on a clear sign: the owner's message starts with a yes or no word
   and does not end with «?», or the reply has a work or closing line («Працює:», «Готово:» as the session's own result,
   «Сесію закрито:»). An owner message that ends with «?» keeps the count, and so does every other case.
   Why: a replay of the owner's last 7 days of chats had 274 of 829 answers to an open question with a non-bare message
   and a reply with no question; many of them were side remarks with the question still open.
   A question asked through the interactive question tool: a PreToolUse hook on `AskUserQuestion` sets the number of its
   questions, a PostToolUse hook sets 0. Not checked: that both hooks run in a background session answered from the
   phone, and what happens when the question is dismissed; check it live first in the build.
6. `sync-app-titles.py` takes a leading `(N) ` before the same name as already right.
7. `self_push.question_of` drops «і ще N»; `docs/features/fewer-pushes.md` ("One format") and the two asserts in
   `tools/tests/test_self_push.py` change with it. The Lead's own «і ще N» counts sessions and stays.
8. Tests for 1-7; the new facts (a title change raises no notification and shows at once; a push takes the app title)
   go to `claude-facts.md` through `dev-kit:facts-keeper`.

Known limit of the pilot: the count may stay after a free-text answer until the session's next question or work line.
