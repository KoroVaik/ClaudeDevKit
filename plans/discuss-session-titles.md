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
- The bridge id is in the job's `state.json`, `bridgeSessionId` (`~/.claude/jobs/<first 8 characters of the session id>/`).
- `sync-app-titles.py` (pc-kit) resets a title to the bare name at logon or restart.

Build (small, one coder brief):
1. dev-kit, a Stop hook in every session with a Remote Control link: count the open questions and, only when the count
   differs from the last one set, PUT `(N) <name>` or `<name>` in a detached process, so a reply never waits on the
   network. A failure is silent; the next reply retries. The last count is kept in a small state file per session.
2. Counting: the items of the reply's question block (`unchanged_line.window_size`, plus the topic form «Питання:
   <тема>» that `self_push.question_of` reads); a request to act («Чекаю на тебе:», «Зроби:», «Тест пушу:») counts as 1;
   a forced line, a push line or a news line keeps the earlier count. After an owner message, a reply with no
   question sets 0. For a Lead the count is its question window (`unchanged_line.waiting`).
3. The owner's message itself changes nothing; the reply after it sets the new count (no flicker).
4. `sync-app-titles.py` takes a leading `(N) ` before the same name as already right.
5. `self_push.question_of` drops «і ще N».
6. Tests for 1-5; the two new facts go to `claude-facts.md` through `dev-kit:facts-keeper`.

Known limit of the pilot: when the owner writes a side remark and the reply does not repeat the open question, the
count goes to 0 although the question is still open.
