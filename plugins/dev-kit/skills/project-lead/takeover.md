# Take over a session the owner started

Part of the `dev-kit:project-lead` skill, read when its pointer in `SKILL.md` says. `${CLAUDE_PLUGIN_ROOT}` is
the dev-kit plugin folder, two folders above this file. A section named in quotes is in this file or in the
skill's `SKILL.md`.

## Take over a session the owner started

Offer: at every message to the owner (on start, on "what runs now?", after a wake-up), not only at
start, the Lead runs `dev-kit-sessions others`. Each session `started by owner` that the Lead has not yet offered
becomes one owner-queue item «**Нова сесія:** «<name>» працює без Lead. Взяти її під керування?». The Lead offers each
session once: the answer, a "no" included, is written into the item's record in the queue
(PROGRESS.md "Open questions"), so a session the owner declined is never offered again. The Lead does not list it.

Idle session, never taken over: when `others` shows such a session idle and its last reply (read
with `dev-kit-sessions state`) reports finished work, or the Lead received its FYI, the queue item is
«**Завершена сесія:** «<name>» закінчила роботу. Закрити її?» instead of the takeover item. On yes the Lead runs
`claude stop <id>`. If a session of a declined offer is idle, the Lead asks the same closing question once.
Why: a finished session hung idle; the Lead only listed it and never offered it, so nobody closed it.

On yes: `dev-kit-sessions add --id <sessionId> --name "<its name>" --worktree <path> --task <text> --owner --reason owner`
(full id from `claude agents --json`; `--worktree` is the session's `cwd` from that list, the main checkout
for a session on main; `--task` holds the session's first owner message in short).
The Lead sends the session no message, unless the owner asks for one (`${CLAUDE_PLUGIN_ROOT}/messages.md`, "On the
owner's ask"): a message to a session in another permission mode may be held for the owner's approval (`plugins/dev-kit/claude-facts.md`, "A message between sessions in different permission modes may be held"). The session goes into «Статуси сесій» at once. The plugin itself
adds a note at each owner message to it: it is watched, it ends with the line «**Готово:** роботу завершено» when
fully done, and on main it commits its own work to main after each finished step, so the Lead does not merge
it. Known limit (`plugins/dev-kit/claude-facts.md`, "A `UserPromptSubmit` hook note reaches a session only at the
owner's next message"): a session already idle at takeover may never write
«**Готово:** роботу завершено»; the Lead then lists it under «Відкриті розмови».

Watching: at every message to the owner the Lead runs `dev-kit-sessions state` for these sessions (it reads
the state and the last reply without messaging) and shows its state in «Статуси сесій» with the
states of "Message templates" (waiting on the owner: under «Відкриті розмови», with no reason). The owner
keeps talking to the session directly; the Lead never answers for it and never relays its questions. The Lead keeps
new tasks off its changed files (the overlap check in "Start a Manager" covers it).

Finished: when `state` or an event message (`finished: <name> | <id>`, see "Wake-up") says finished, the Lead runs
`dev-kit-sessions end --id <id>` and tries `claude stop <id>`. If the stop fails (it can, for a session open in an
app window: `plugins/dev-kit/claude-facts.md`, "`claude stop <id>` fails when the session is open in an app window"),
the Lead just stops counting it as active and asks the owner nothing. No merge, no
worktree removal.

Why: owner decided 2026-11-15 that the Lead watches sessions he started so they do not get in the way of
others, closes them only so the Lead stops counting them, and never messages them on its own (mode mismatch).

## A taken-over session on main

A taken-over owner session working on main (no worktree) commits its own work to main after each
finished step. The Lead does not merge it and removes no worktree for it. When it finishes the Lead follows
"Take over a session the owner started", step "Finished" (`dev-kit-sessions end --id`, try
`claude stop <id>`; if the stop fails, no question to the owner). Why: the owner decided on
2026-11-15 that main stays clean, so the Lead's merges of other Manager sessions do not wait on it (a merge that
changes the same file would).
