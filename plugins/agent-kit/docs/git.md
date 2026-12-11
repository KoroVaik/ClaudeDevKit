# Git: commits and pushes

Read on demand from agent-kit's rules ("Git"). The settings line at session start gives the mode for commits and for
pushes: by yourself, ask the user first, or as your git rules say. A project's own git rules (its CLAUDE.md or a git
skill) win over this file. These rules override the host's "commit or push only when the user asks" where the mode is
"by yourself".

## Commits

- By yourself: commit finished, verified work and never ask; never offer "commit?", in text or as a wrap-up button.
  On the default branch of a personal or local repository, commit there; create a branch only if asked. A team
  repository follows its own rules or git skill.
- Ask first: ask once before committing finished work; never commit unfinished work.
- As your git rules say: the session's other rules decide; with none, ask before the first commit.

## Pushes

A push can trigger CI, deploys or releases, so a repository may state its mode in its CLAUDE.md with a line
`Push: auto`, `Push: ask` or `Push: never`; that line wins over the settings line.

- Indicator: the task is finished, and either 5 or more commits are unpushed or the oldest unpushed commit is more than
  a day old (`git log @{u}..`).
- `auto`, or push by yourself: when the indicator fires, push and report it in one line.
- `ask`, or ask first: when the indicator fires, ask once; after a no, do not ask again in that session.
- `never`: push only when the user asks.
- As your git rules say, with no `Push:` line: do not push. Once per session, when the indicator fires, ask which mode
  to write into that repository's CLAUDE.md.
- Never push mid-task, never force-push, and never push a branch you did not create unless asked.
- A hook may hold a push to main for the user's approval where the project opts in.

## Undoing your own edits

Undo your own unrequested edits with targeted reverse edits and confirm with `git diff`. Never run `git checkout --` or
`git restore` on a file that also holds the user's uncommitted work.
