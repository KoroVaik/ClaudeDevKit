# Keep Claude app facts

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
The official docs say almost nothing about how the Claude apps behave in practice (the desktop and phone apps,
Remote Control, background sessions, hooks). Agents learn it the hard way. One file keeps what was learned, so
every session finds it before it relies on an app, and the facts stay true as Claude changes.

## Rules
### One file, by app, one home per fact
All facts sit in `plugins/dev-kit/claude-facts.md`, grouped by app or area. A fact, its date and its check live
only there; a skill or rule keeps what to do and links to the fact. Not a separate plugin: dev-kit is enabled in
every project of the owner. Not the owner's local docs: they are on one machine and keep no history.
Why: owner, 2026-11-23: such facts were scattered over skills, scripts and notes,
and one of them had two contradicting wordings.

### Every fact has a date, a version, a check and a status
Each entry says what happens, the workaround, the app and Claude Code version, the date, how it was checked and
how to re-check it, and a status: `checked`, `doubtful` or `outdated`. Agents trust `checked` and treat
`doubtful` as a hypothesis.

### Only the facts agent writes it, no owner yes per fact
The `dev-kit:facts-keeper` agent matches each new fact against the file for duplicates and contradictions and
writes it in the one format. It never writes a rule.
Why: owner, 2026-11-23: «обовязково апдейт клод фактів через спец агента, щоб все було стандартищовано».

### Collected in the background, with no questions
The daily scan of session transcripts finds Claude app errors (a failed send to a session, a refused launch) in
every project, PC Service and the home folder included, and routes them to the ClaudeDevKit retro. An agent that met a
quiet quirk and worked around it adds one line with `rules-kit add`. Sessions are not made to report facts.
Why: owner, 2026-11-23: collecting facts must not add questions for the owner.

### Re-checked weekly and after a Claude update
The daily scan raises a line when Claude Code's version changes and once a week, so the news run of the ClaudeDevKit
retro starts and has the facts agent re-check the file. It runs only safe checks; a failed one marks the fact `doubtful`. Facts only the owner can
see (a phone push, what the phone app shows) are not asked: they wait in one parked item the Lead's retro list shows,
and a fresh observation from another session settles one.
Why: owner, 2026-11-23: «або ж інша сесія внесе факт по цьом питанню, а так ок»; not asked: owner, 2026-11-24
(the retro asks him nothing, [Fix agent problems in the retro](fix-agent-problems-in-the-retro.md)).

### Every session learns of the file
Each session of a project that enables dev-kit gets one line at its start, from a dev-kit hook, that says to read the
matching section before relying on how a Claude app behaves.

Known limits: helpers do not get this line; one learns of the file only from its brief or its own rules.

## Acceptance criteria
- A session in any project gets a failed send to another session: the next news run of ClaudeDevKit, a week later at most, hands it to the facts agent.
- The scan sees a newer Claude Code version: a news run of ClaudeDevKit re-checks the facts within a day.
- A doubtful fact only the owner can check is parked and listed in the Lead's retro list, never asked.
- A fact appears once in the plugins; the rules that rely on it link to it.

## Built in
- `plugins/dev-kit/claude-facts.md`
- `plugins/dev-kit/agents/facts-keeper.md`
- `plugins/rules-kit/scripts/retro.py`
- `plugins/rules-kit/skills/retro/SKILL.md`
- `plugins/dev-kit/scripts/install_check.py`
