# Push to main after the owner's yes

Epic: [Run a task through the process](../epics/run-a-task.md)

## Purpose
In a project where main deploys, a push to main puts work on prod. The owner wants to give a clear «так» to each such
push and not run any file himself; the Lead pushes after his «так». A hook stops a push to main made by mistake.

## Rules
Why: owner, Zhratva «Discuss: push-approval», 2026-12-06 (Zhratva `plans/push-approval.md`, «Owner's approval»): the
Lead gave him a `.cmd` file to push, assuming a push ban he had lifted on 2026-11-22; «Херня правило. Ти просто маєш
вимагати від мене чіткого апрува». No push ban comes back: it also blocked his own «так».

### Who it covers
A project whose profile `.claude/dev-kit.md` has the row `| main deploys | yes |` in its `## project-lead` table. Other
projects are not touched.

### The Lead's question and push
Before a deploy the Lead asks one plain question naming what goes to prod («Викладаємо на прод обід на одного? (пуш у
main)»). Right after the «так» it runs `dev-kit-push-approve --words "<his words>"` in the main checkout and pushes
itself (`dev-kit:project-lead`, "Hard bans").

### What the hook stops
Any `git push` in Bash or PowerShell that would update main: an explicit `main` target, a refspec ending in `main`
(`HEAD:main` included), a bare push while on main, `--all`, `--mirror`, any remote, `git -C <path> push`. It passes
only when the session works in the main checkout (not a worktree), the approval is at most 10 minutes old and its
commit equals the local main. The hook deletes the approval when it lets the push through: one «так», one push. On a
stop it says why in one line. The approval file is `dev-kit-push-approval.json` in the repo's git folder, so it is
never committed. Known limit, accepted by the owner: it stops mistakes, not a session that writes the approval itself.

## Acceptance criteria
- In a scratch repo with the row: a push to main without an approval is stopped.
- With a fresh approval it passes once; the next push is stopped.
- From a worktree it is stopped, approval or not.
- A project without the row pushes as before.

## Built in
- `plugins/dev-kit/hooks/push-approval.py`
- `plugins/dev-kit/bin/dev-kit-push-approve`
- `plugins/dev-kit/hooks/hooks.json`
- `tools/tests/test_push_approval.py`
