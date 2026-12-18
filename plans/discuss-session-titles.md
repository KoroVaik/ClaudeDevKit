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

Owner's additions (2026-12-18): «Подумай як зробити все надійно і щоб не витрачати лишні токени на цей механізм»;
«І ще потріьно якось щуб були актуальні числа завжди, або знак питанря замість числа якщо статус невідомий по якійсь
причині. Тобто краще невідомий ніж хибний»; «Так» to the plan with «(?)» and the regular check, and to the start of the
build in this session.

Build (small, two coder briefs: 1-5 and 7 in dev-kit; 6 in pc-kit; 8 in both):
1. dev-kit, new `scripts/title_count.py`. The mark (`0`, `N` or `?`) is a pure function of the session's transcript
   (read from its end) plus the mark stored before, so the hook and the regular check use the same code and cannot drift
   apart. The title is `(N) <name>`, `(?) <name>` or `<name>`. The PUT is inside the script (same env overrides for tests
   as `sync-app-titles.py`; no import from pc-kit). Only a session with a job that has a `bridgeSessionId` gets a mark.
   Hooks: Stop, UserPromptSubmit, PreToolUse and PostToolUse on `AskUserQuestion`. They never block, print nothing (no
   tokens) and make no model call.
2. State: one small file per bridge id: name, wanted mark, last title set, time. The hook writes the wanted mark and,
   when the title differs from the last one set, starts a detached sender. The sender rereads the wanted mark and the
   login token before each PUT, records the title as set only on success, and retries a few times with growing pauses.
3. One shared count function, used by `self_push.question_of` too, so both read the same block: numbered items of the
   question block; a block with text but no number is 1; the topic form «Питання: <тема>» counts all its items; a
   request to act («Чекаю на тебе:», «Зроби:», «Тест пушу:») is 1. A forced line (`unchanged_line.is_forced`), a push
   line and a news line are checked first and leave the mark. The English titles («Questions:», «Recommend agreeing:»)
   count too, in the new function only, not in the Lead's constants.
4. For a Lead the count is every question that waits: its window plus the N of the line «і ще N питань» under it.
5. When the mark changes (unknown is better than wrong):
   - a reply with questions: N;
   - an owner message while questions are open: a bare answer (yes/no word, «+», «-», numbers) in a talk: 0 at once;
     a message that ends with «?»: the mark stays; any other message, and every answer to a Lead: `?` until the reply;
   - the reply to it has no question: 0 when one question was open and the owner's message starts with a yes or no word
     and does not end with «?», or when the reply has a work or closing line («Працює:», the session's own «Готово:»,
     «Сесію закрито:», «Обговорення закрито:»); the old N when the owner's message ended with «?»; else `?`;
   - a reply with no owner message before it and no question: no change;
   - `AskUserQuestion` waits (a tool call with no result yet): the number of its questions; answered: 0;
   - a new transcript after a `/clear` resume, or an unreadable one: `?` if the mark was not 0, until a reply settles it.
   - a reply with no block whose last line ends with «?»: `?`.
   Replay of the last 7 days on the built code, before the line above: about one such answer in four ends as `?`.
   Not checked: that the two tool hooks run in a background session answered from the phone; checked live after the build.
6. Regular check: `title_count.py sweep` recomputes the mark of every job with a bridge id that is in the state or live,
   and sets a title that differs; every 10 minutes it also reads the real title back (GET) and repairs it. An archived or
   gone session's state file is removed. The watcher (`watch-servers.ps1`) runs it at most once a minute, with a time
   bound, and a failure only logs a warning once. `sync-app-titles.py` takes a leading `(N) ` or `(?) ` before the same
   name as already right.
7. `self_push.question_of` drops «і ще N»; `docs/features/fewer-pushes.md` ("One format") and the two asserts in
   `tools/tests/test_self_push.py` change with it. The Lead's own «і ще N» counts sessions and stays.
8. Tests for 1-7; the new facts (a title change raises no notification and shows at once; a push takes the app title)
   go to `claude-facts.md` through `dev-kit:facts-keeper`.

Known limit of the pilot: with the PC off or offline the phone keeps the last title.
