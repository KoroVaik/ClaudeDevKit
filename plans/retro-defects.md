# Four small defects the retro found

Status: built 2026-12-24, waits for the merge. Started by the Lead with no owner ask (defects marked `(retro)` in BACKLOG.md, not large).

## Defects

1. The retro counts other projects' returns for a project's item: `returned_count`, `plugins/rules-kit/scripts/fixes.py`
   (36 counted, 0 its own).
2. The pc-kit resume note is counted as an owner message: `plugins/rules-kit/scripts/parts.py`.
3. An unfinished check alone makes a retro due, a needless wake: `plugins/rules-kit/scripts/retro_items.py`.
4. A session letter is refused twice in a row, first for the kind word and then for the mailbox; the first refusal should name
   both: `plugins/dev-kit/hooks/message-form.py`.

## Success

- Each defect: its cause checked first, a test that fails on the old code, the feature doc it links to still true.
- Defect 3: a retro that is due for another reason still picks the unfinished check up; the check is not lost.
- The four items leave `BACKLOG.md`.

## Also in this branch

- `plans/retro-tasks-2026-12-24.md` is merged. Its two points not checked live (the moved heredoc in a running session, the
  `FILL save` order to a real Manager past a third of its context) go to the end of `BACKLOG.md` as one live check each, and that
  plan is then handled as a done plan.

## Bounds

- Start no real retro run; do not stop or restart live sessions or the PC's servers.

## Result

- Defect 1: confirmed on the real store (an item of Prishch: 48 counted, 0 its own). A project's own item now counts only its project's
  problems (by the session's project); an item of a plugin or the global rules still counts every project's.
- Defect 2: the transcript calls the note typed by a human. It is now no owner message, shows to the readers as `message (script)`, and a
  session that holds only it is no work to check. The same fix is in spend-kit's
  copy of the test. A test ties the texts to pc-kit's own.
- Defect 3: a waiting check is named only beside another reason; `rules-kit check` still reads every fixed item in each run. A project
  with no other reason gets its check at the latest with the 3 days since the review, once there is a message.
- Defect 4: the first refusal to a session with a mailbox names the kind words and the send command (for the owner's ask: ДОРУЧЕННЯ).
- Each has a test that fails on the old code.

Spend: ~0.3% of the weekly limit, estimate; API: 0 USD
