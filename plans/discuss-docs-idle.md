# The weekly docs session in a project with no activity

Owner, 2026-12-23 (chat of L: ClaudeDevKit): «Мені цікаво, зараз запустилась сесія для валідації документів в проєкті
Прищ. А що воно там валідує, якщо в проєкті не було жодної активності за тиждень? Мені просто цікаво. Зупиняти там нічого
поки не треба. Запусти дискашн, нехай він провалідується.»

## What the Lead already saw (2026-12-23, read-only)

- The start rule is `plugins/dev-kit/scripts/docs_weekly.py` (its module doc, `hook-start`): the session starts when the
  last finished run is over 7 days old. It does not look at whether the project changed.
- Prishch, 2026-12-23: `Docs: Prishch` started at 15:46, when the automation was switched back on, and committed f85d7b6,
  0b3a18d and 5ea35d5; `M: Docs 2026-12-23` works on its findings now, and `Retro: Prishch` runs too.

## Success

The owner knows what the session checked and what it found in a project with no changes, what it cost, and decides whether
such a run should start at all. Nothing running is stopped.

## Checked in the talk (2026-12-23)

- The run compares the docs with the code; it is not about the week's changes. The code of Prishch last changed 2026-12-02,
  yet the run found 8 open items, all old (one real defect: `prishch.py check` exits 0 on a failed build).
- Cost, units of the store of records: this run 2.17 M (about 0.34 % of a weekly limit of 641 M), its Manager 1.9 M and
  still running at 16:06; the runs of 2026-12-07 and 2026-12-15 0.32 M and 0.36 M: they looked only at the recent
  commits, with no reviewer helpers. The skill sets no depth, so each session picks its own.
- A feature's «Built in» section names its code paths, so changed code leads to the docs to check.

## Owner's approval

- No changes in the project since the last run: no run at all (owner, 2026-12-23: «Якщо нема змін, то взагалі ніякого
  аналізу»).
- The depth of a run follows the amount of changes since the last run (owner's idea, 2026-12-23: «в залежності від
  кількості змін, має вирішуватися глибина аналізу»).
- A run that starts also checks one part of the old docs, those no run has checked for the longest time; a record of which
  doc was checked when is kept, so the runs go through all of them bit by bit, never all at once (owner, 2026-12-23: «є
  сенс вести облік», «їх потроху перевіряти»).
- Changes only in the documents start no run either; the next run looks at them (owner, 2026-12-23: «Так»; his reason: look
  only at a log of the work on the project).

## Build details (technical, set by the session)

Holds for every project with a lead. Source of the changes: git history. The owner remembered a mandatory changelog file in
dev-kit; checked 2026-12-23: there is none (`dev-kit:documentation` and `check_docs.py` even warn on a changelog in `docs/`).

- `docs_weekly.py`, `hook-start`: one more condition after the present ones. `docs.json` keeps `docs_commit`, the main
  checkout's HEAD when the last finished run started. A run starts only when `git diff --name-only <docs_commit> HEAD` names
  a file that counts. Not counted: `docs/`, `plans/`, `PROGRESS.md`, `BACKLOG.md`, `IDEAS.md`, `README.md` in the root, and
  rule text (`CLAUDE.md` files, `.claude/`), which is the retro's. No `docs_commit`, or a commit git does not know: it starts.
  With nothing counted it stamps nothing, so the first session start after a real change starts the run at once if the last
  one is over 7 days old. A code fix made from a run's own items counts as a change and may start one more small run.
- New `dev-kit-docs scope`: prints the changed files since `docs_commit`, the docs to check for them (a doc whose «Built in»
  or text names a changed path, and every changed doc), and the old part: the 5 docs with the oldest check date, never
  checked first. The record is `docs_checked` in `docs.json`, path -> date; a deleted doc leaves it.
- `dev-kit-docs done` also writes `docs_commit` and the check date of the docs named by `--checked <path> ...`.
- `dev-kit:maintain-project-docs`, weekly run: checks against the code only the docs of `scope`, so the depth follows the
  changes; a reviewer helper only when they are more than the session can read itself (over 5 docs). The cheap checks of the
  whole project (the docs check, plans, status, backlog) stay in every run.
- Docs: `docs/features/tidy-the-docs-once-a-week.md` (rules and criteria). Tests: `tools/tests/test_docs_weekly.py`.
- Builder: this session itself, through one `dev-kit:coder` (script and tests); the skill text through the `edit-rules` slot.

Success: with only docs changed since the last run the hook starts nothing; with one code file changed it starts a run, and
`scope` names the docs of that file plus 5 old ones; two runs in a row name different old ones.
