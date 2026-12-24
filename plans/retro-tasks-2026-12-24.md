# Retro tasks of 2026-12-24

Status: built 2026-12-24, waits for the merge. Started by the Lead with no owner ask (retro `task:` lines, the top item of BACKLOG.md).

## Tasks

1. Broken test on main, first: `tools/tests/test_agent_kit_session_line.py`, `test_helpers_get_only_the_sections_for_all`
   (line 175): `## Message forms` is not in the session text since agent-kit 0.2.52, because the rules grew past what the
   parts hold and the last sections fall out (the session is told to read `rules.md` instead). Find which is right: the text
   made to fit again (shorter rules with the same meaning), or the test. Do not just loosen the test: the rule text a session
   needs at its start should reach it.
2. Revert commit c5b0985c (revert of agent-kit/shell-traps-doc-never-read). `windows-traps.py` moves a quoted heredoc body
   into a temporary file by itself (it refuses only an unquoted one), and the heredoc sentence leaves
   `hooks/session-line.py:55` (35 wasted commands a day). (item agent-kit/shell-traps-doc-never-read)
3. `session_mailbox.py` holds a batch of only `ПРОГРЕС` letters with no growth until another letter comes.
   (item dev-kit/progress-letter-wakes-lead)
4. The script that prints the `fill:` line sends the save-a-handoff order itself. (item dev-kit/fill-order-by-script)
5. `question-reader` returns advice with the reason «не знайдено» only with how much was looked at.
   (item global/unchecked-guess)

## Success

- Each task has a test that fails on the old code (task 5: a rule text, checked by the rule-edit skill).
- Nothing a `ПРОГРЕС` with a grown estimate says is held: it still reaches the Lead at once.
- Task 4: a talk session keeps its own `FILL self` line; the Lead's skill text says what the script now does.
- `BACKLOG.md`: the top item goes when all is built.

## Also in this branch

- Live checks left by «M: Ідеї не гаснуть» (`plans/bring-back-started-sessions.md`, «Result»): one BACKLOG.md item, at the end:
  a session Claude closed for low memory comes back through the new Watcher, and one closed by `claude stop` and opened again is
  active in the app. That plan is then handled as a done plan.

## Bounds

- Do not stop, restart or respawn live sessions, leads or the PC's servers; test with stubs and temporary folders.
- `c/memory-broker` (a talk on sharing the PC's memory) is not this topic.

## Result

- Task 1: neither the text nor the test was at fault: the parts were packed strictly in order and stood half empty. Whole sections now fill
  them (about 5,800 characters spare); no rule was shortened, the test stands and a new one checks every section.
- Task 2: the move works only in a `bypassPermissions` session (elsewhere a prompt would hide the code) and never for a body a shell runs.
  Not checked live: the hook inside a running session (tested by the hook's output run in Git Bash).
- Task 3: held letters come with the next other letter; the Lead runs `mail read` before writing a time left.
- Task 4: a Manager gets `FILL save: ...` and sends its Lead the handoff file name; the Lead starts the fresh one as before.
  Not checked live: a real Manager past a third of its context.
- Task 5: the reader's new line `без міри`.
- Checks: full test set 112 files OK, lint 0 errors, a code and a rule review with their findings fixed.

Spend: ~0.4% of the weekly limit, estimate; API: 0 USD
