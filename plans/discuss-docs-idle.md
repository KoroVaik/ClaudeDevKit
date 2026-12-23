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
  checkout's HEAD when the last finished run started: the hook stores HEAD under `docs_start_commit` with `docs_started`,
  and `done` moves it to `docs_commit` and deletes the key (a run started by hand, with nothing stored: `done` takes the last commit before
  the session's worktree, else HEAD). A run starts only when `git log --name-only <docs_commit>..HEAD` names a file that
  counts. Not counted: `docs/`, `plans/`, `ideas-evidence/`, `PROGRESS.md`, `BACKLOG.md`, `IDEAS.md`, the root `README.md`,
  and rule text (`CLAUDE.md` files, `.claude/`), which is the retro's.
- The run's own fixes never count, code fixes too (the owner agreed to the reason «інакше перевірка щотижня запускалась
  би через власні виправлення»): the commits of the docs session and of its `M: Docs <date>` Manager carry the trailer
  `Docs-run: <date>`, and the hook leaves out commits with it. The rule goes into
  `maintain-project-docs/SKILL.md` (the session's own commits) and `project-lead/background.md` (the Manager's brief).
- No `docs_commit` yet (the first time after the release): the last commit before `docs_started`, else before `docs_done`,
  stands for it; with neither stamp the run starts.
  The hook writes the stand-in as `docs_commit` together with `docs_started`, so a crashed first run is still retried. A commit git does not know: the same stand-in. A git call that failed
  or timed out: no start, tried again at the next session start. With nothing counted the hook stamps nothing, so the
  first session start after a real change starts the run if the last one is over 7 days old.
- New `dev-kit-docs scope`: prints the changed files since `docs_commit`, the docs to check for them (a doc whose «Built in»
  or text names a changed path, and every changed doc), and the old part: the 5 docs with the oldest check date, never
  checked first. Docs here: the `.md` files the docs check reads, without rule text, index files, `plans/`, `PROGRESS.md`,
  `BACKLOG.md` and `IDEAS.md`. The record is `docs_checked` in `docs.json`, path -> date; a deleted doc leaves it.
- `dev-kit-docs done` also writes the check date of the docs named by `--checked <path> ...`.
- `dev-kit:maintain-project-docs`, weekly run. Only the docs of `scope`: features and tech files against the code, Known
  limits, findings, two homes, names, the other kinds of the standard; a rule-text finding met there goes to the retro as
  now. Whole project, every run: the docs check, files nothing links to, plans, status, backlog, ideas' format, leftovers.
  Reviewer helpers only when the docs for the changes, without the 5 old ones, are over 5.
- Old items while no run starts: nothing new is built. An owner item is also a question in the project's `PROGRESS.md`,
  «Open questions», which the Lead shows from its own queue with no docs run; the other open items are fixed by the
  `M: Docs` Manager right after the run, and one parked on an outside event waits for the next run (say so in the feature file). The run's `old` list stays as an extra reminder on the next run.
- At the release, once: set `docs_commit` in each project's `docs.json` to the last commit of its latest docs Manager made
  before the trailer existed (Prishch: e9e91a4 or a later one of «M: Docs 2026-12-23»), so those fixes start no run.
- Docs: `docs/features/tidy-the-docs-once-a-week.md` (rules and criteria). Tests: `tools/tests/test_docs_weekly.py`
  (an unknown commit, a failed git call and the trailer, a crashed first run and a leftover start commit each have a test).
- Builder: this session itself, through one `dev-kit:coder` (script and tests); the skill text through the `edit-rules` slot.

Success: with only docs changed since the last run the hook starts nothing; with one code file changed it starts a run, and
`scope` names the docs of that file plus 5 old ones; two runs in a row name different old ones.
