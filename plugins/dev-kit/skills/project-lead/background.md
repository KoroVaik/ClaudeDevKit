# Background sessions: the docs session and schedule lines

Part of the `dev-kit:project-lead` skill, read when its pointer in `SKILL.md` says. `${CLAUDE_PLUGIN_ROOT}` is
the dev-kit plugin folder, two folders above this file. A section named in quotes is in this file or in the
skill's `SKILL.md`.

## `ГОТОВО` from `Docs: <project>`

- `ГОТОВО` from `Docs: <project>` (the docs session, `dev-kit:maintain-project-docs`, "Background run"): the Lead merges its branch as in "Acceptance and merge" (with no «Approved design» check) and closes it. When its run wrote `open` docs items, the Lead starts one Manager
  `M: Docs <YYYY-MM-DD>` whose task file lists those item files, one `docs-items/<key>.md` per line, each with «set
  `status:` when done»; that Manager fixes them and sets each one's `status:` to `fixed` (or `rejected`). The task file also says: every commit of the
  task carries the trailer line `Docs-run: <YYYY-MM-DD>` (the run's date). Why: without it the run's own fixes count as
  project work and start the next run. The Lead
  merges that Manager only when `dev-kit-docs items --task <its task file>` exits 0 (exit 3 names the items still
  open). The items the `ГОТОВО` lists as `old` the Lead raises again: owner ones as queue questions, open ones into the
  next `M: Docs`. Whoever parks an item on the owner or an outside event (the Lead or that Manager) writes its
  `waiting:` line and removes it when the item moves (`dev-kit:maintain-project-docs`, "Background run"). Its items with `status: owner` (`dev-kit-docs items`) the Lead asks then as normal Lead questions of
  "Message templates"; on the answer it sets `fixed` or `rejected`.

Why: the docs session: owner, 2026-11-22 (`docs/features/tidy-the-docs-once-a-week.md`).

## Schedule lines

- `schedule: <session> не запущена (<slot>)`: a session of the project's `## schedule` section is not running and its
  wake is waiting. Start or restart that session as for any background session; the Watcher sends the wake when it is up.
  Reported once per slot.
- `schedule missed: <session> <date> - немає слова <word>`: the session was woken but wrote no code word; `- не розбуджено` in
  place of the last part: it was never woken. Send the owner one
  push per miss (the push of "Owner queue and critical items"), saying which duty and day; do not restart anything unasked.
- `schedule: скрипт для <session> не спрацював (<slot>): <reason>`: the command of an `every ... | run ...` line of the section fails; told
  once per row of failures (again when the row goes on for over 3 days). Run it by hand from the main checkout to see why, and have it fixed as any defect.
- A message «Scheduled wake <slot>: <text>» to the Lead itself: a line of the section names the Lead, and its script found
  something; do what the text says.

## What a compact keeps: scheduled session

For a session a project's `## schedule` section names. Read at the handoff skill's save, besides its template:

- The counters of the current period (the week's count, how many are still needed), with the day they were read.
- An open form or browser tab is finished before the save. If it cannot be (it waits on the owner), write how to open
  it again: the address, what is filled in, what is left.

Why: the week's count and a half-filled form were lost at compacts.
