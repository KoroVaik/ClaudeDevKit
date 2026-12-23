# A letter sent from another folder reaches its session

Status: built, waits for the merge.

From «L: Job», 2026-12-23 19:34: «Retro: Job» ran `dev-kit-sessions mail send --to "L: Job"` from its temp folder
(`~/.claude/jobs/<id>/tmp`) at 16:11; the command said «mail sent», exit 0, but the letter 20261223151149-e614 lay in
`~/.claude/dev-kit/.claude-64e052d4e6/mail/`. `L: Job` never got it; its ГОТОВО was found by hand at 19:34.

## Cause (checked by the Lead)

- `mail send` takes the store folder from the current folder (`--project`, default `.`). `~/.claude` is a git repository of
  its own, so the letter goes to a project no watcher serves.
- That folder holds 8 letters since 2026-12-07 (to L: ClaudeDevKit, L: Zhratva and L: Job, three of them ГОТОВО of a Manager
  or a retro, one ПИТАННЯ), all never delivered. It also holds `handoff.json` and `handoff-54cde1f3-....json`: other commands
  that write state may have the same fault (`in_claude_folder` in `sessions.py` already guards some).

## Success

- A letter sent from any folder lands in the store of the receiver's project (by the receiver's session id or folder), so
  its watcher brings it; when that project cannot be told, the command refuses with an error and a non-zero exit, never
  «mail sent».
- Every other `dev-kit-sessions` command that writes project state is checked for the same fault, `handoff save` and the
  progress clock first; each finds the right project or refuses.
- A letter to the Lead sent from a worktree, from the main checkout and with `--project` works as today.
- Tests hold a send from `~/.claude/jobs/<id>/tmp` (throwaway folders only).
- The 7 old letters (not Job's: handled): read each, look whether its matter was settled since; the open ones are listed in the task
  file for the Lead. Move or delete nothing there.

## Built

- `mail send` stores the letter in the receiver's project (`receiver_store` in `sessions.py`); project unknown, or two
  projects with a live session of that name: exit 2, nothing stored.
- `handoff` and `mail` without `--project` use the session's own project from the session list; the other commands use the
  current repository, then the session's. State writes with no project known exit 1: `add`, `end`, `rekey`, `mark`,
  `restart request|ready|clear`, `handoff save|go|request|refuse|clear`, `mail read|done|late|late-mark`.
- The progress clock stays in the sender's project, so a `ПРОГРЕС` from a temp folder now moves it.
- New tests in `test_mailbox.py`; the four of the defect fail on the old code, the others hold the usual sends (a worktree,
  the main checkout, `--project`) and the edge cases of the review.
- Release: routine. Messages were lost, but seldom (8 in 16 days) and found by hand; the command loads from the repo
  folder, so the fix works at the merge with no restart.
- Not changed: `lead-mail-inject.py` and `message-form.py` still go by the session's current folder. A Lead that stands in
  another folder sees its letters through the watcher only, not at the owner's message.

## The 7 old letters

Read 2026-12-23, nothing moved or deleted.

| Letter | From, to | State now |
|---|---|---|
| 20261207010704-e307 | «M: Сесії Interaction...», L: ClaudeDevKit, ПИТАННЯ: a global rule exception for the model of «Interaction:» | settled: the global rule says a skill may name its own exception, `interaction.md` names it |
| 20261213233731-2a2d | Retro, L: Zhratva, one `task:` line (a hook for feedback talks) | settled: `tools/hooks/talk-question-context.py` is on main |
| 20261217140200-9c75, 20261217143256-a46d, 20261217152138-0267 | «M: Вибір і вкладка Смаки», L: Zhratva, two ЧЕКАЮ and the ГОТОВО of `c/lunch-filter-tastes` | settled: the branch is in Zhratva's main |
| 20261217222337-18f5 | «M: План без окремого питання», L: ClaudeDevKit, ГОТОВО of `c/plan-no-question` | settled: in main (dev-kit 0.1.277) |
| 20261217231321-84c9 | Retro, L: Zhratva | one part open, below |

Of the last one: the background-command variable is set and in the Claude facts, the ComfyUI fix is on main, the review
loop is in Zhratva's `IDEAS.md`, the sandbox guide is on main. Two of the four old fixes it asked about were later marked
`worked`. **Open:** the retro's log has no later verdict on `feedback-run-vs-feature` and `ui-chip-two-homes`; the retro
advised to keep both. Nothing is needed if they stay.

The two handoff markers in that folder are from 2026-11-30, both of moves long past.

Spend: ~0.2% of the weekly limit, estimate; API: 0 USD
