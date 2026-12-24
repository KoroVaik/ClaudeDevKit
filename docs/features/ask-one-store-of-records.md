# Ask one store of records

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

Tech: [Store of records](../tech/record-store.md).

## Purpose
One store on this PC holds the records of all projects (sessions, wakes and moves, limits, spend, tool calls), so a
question gets its answer from one place by any filter, not by collecting parts from many files. Owner: «Поминен бути
зручний механізм для отримання інфи, а не постійне збираня інфи по частинам».

## Rules
### One place to ask
- The owner asks in plain words; any session (a Lead, PC Service, a Manager, the retro) answers from the store by any project,
  session, time, kind of event, model, helper or tool. No new screen.
- The answer holds everything recorded up to the moment of the question.

### A gap is recorded
- When the store cannot answer, the session at once adds the missing record to this repository's work list
  (`IDEAS.md`: what was asked, what is missing) instead of only collecting it by hand.

### Every problem in one format
- Every sign of a problem goes into the store in one format: kind, session, place, cost, cause, fix. The retro looks for
  patterns and causes in it, from repeats the store counts, not from single cases.
- A rise of the limit that this PC's records do not explain is marked.
- Signs of how good the work was are kept too, in one format of their own: test runs, the owner's correcting messages,
  bugs found after a task was accepted. How they are used: [the retro](retro-finds-patterns.md), "The figure shows how good
  the work was".
- The Lead records the outcome of a task when it closes it: accepted, redone or cancelled.
Why: owner, 2026-12-02: «повинні бути стандартизовані точки з проблемами які потім розбиратиме модель і шукатиме
патерни і причини цих проблем».

### What it keeps
- All spend data the records of this PC hold: tokens by kind, model, effort, skill, helper, sizes, causes of a cold cache.
- Facts only, no conversation texts: who, when, what, how much, and a pointer to the conversation. One exception: a helper's
  launch and a background command keep 2-3 words of their description, so waits of one kind can be compared;
  a background command also keeps a yes/no mark whether it only serves something or waits for the owner.
- Kept forever; a copy on this PC once a week.
- A local file outside any repository; nothing is sent anywhere.
Why: owner, 2026-12-02, «Окей» to: no conversation texts, only facts and a pointer; kept forever; a weekly copy on this PC.
The 2-3 words: owner, 2026-12-04.

Known limits: what no file kept before the store existed cannot be restored.

## Acceptance criteria
- «Хто розбудив L: Zhratva вчора і скільки це коштувало» is answered from the store in one query (One place to ask).
- A question with three filters at once (project, day, helper type) needs no new script (One place to ask).
- A question it cannot answer leaves one new work-list entry (A gap is recorded).
- After a rotation of the watchdog's log its old lines are still in the store (What it keeps).
- Repeats of one problem are counted by kind and place in one query (Every problem in one format).
- No conversation text and no full command is found in the store, only the 2-3 word descriptions (What it keeps).

## Built in
- The command and the importers: `plugins/dev-kit/scripts/records` (`records.py`, `transcripts.py`, `sources.py`,
  `derive.py`, `quality.py`), `plugins/dev-kit/bin/dev-kit-records`.
- How a session asks and records a gap: `plugins/dev-kit/records.md`.
- Live records: `plugins/pc-kit/scripts/records-lib.ps1`, `plugins/pc-kit/scripts/watch-servers.ps1`, `plugins/dev-kit/scripts/sessions.py`,
  `plugins/spend-kit/scripts/statusline.py`.
- Problem points: `plugins/dev-kit/scripts/records/derive.py`, `plugins/spend-kit/scripts/spend.py`, `plugins/rules-kit/scripts/retro.py`.
- The Lead's outcome record: `plugins/dev-kit/skills/project-lead/SKILL.md`, `dev-kit-sessions end --outcome`.
