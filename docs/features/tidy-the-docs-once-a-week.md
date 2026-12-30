# Tidy the docs every two weeks

Epic: [Keep docs and tests in order](../epics/keep-docs-and-tests-in-order.md)

## Purpose
The docs of every project with a lead are audited against the documentation standard once in two weeks by a background
session that fixes the trivial problems itself, leaves the rest as items and ends, so you answer only what is
really yours.

## Rules
### One run in two weeks, on the freshly fixed rules
Once in two weeks, when the project changed (next rule), after the project's retro session has ended and its branch is merged (or 48 hours after it), a
background session «Docs: <project>» runs `dev-kit:maintain-project-docs` in its background mode. With no retro
in that time it starts on its own after 14 days. A SessionStart hook of dev-kit starts it (it reads the retro's run
file in the rules-kit folder to wait for the retro and its merge); there is no PC Service task and no scheduled task. It runs for every project that has a lead.
Why: owner, 2026-11-22: run the docs upkeep after the retro, so it uses the updated rules, and by itself, not by hand. Lead's decision, 2026-12-30: every two weeks, not every week: the runs and their follow-up tasks cost about
2.7% of the weekly limit a week; a stale doc may stand a week longer (`plans/cheaper-upkeep.md`).

### Only when the project changed
No run starts while nothing in the project changed since the last run. Changes only in the docs, plans, status, backlog,
ideas or the project's own rules start none either (in the plugin repo the plugins' skills and rule files are the work itself, so they do count), and neither do the fixes the run itself brought, in code too; the next run
looks at the changed docs. An item that waits on an outside event then waits for the next run; a question to you stays in the
Lead's own list and does not depend on the run.
Why: owner, 2026-12-23: in a project nobody touches for half a year the sessions would start forever for nothing.

### As deep as the changes, plus a few old docs
A run checks against the code the docs of the changed parts and the docs that changed, so few changes make a small run.
Each run also takes 5 old docs that were not checked for the longest time; a record keeps which doc was checked when, so
the runs go through all of them bit by bit. The cheap checks (links, plans, status, backlog) cover the whole project every time.
Why: owner, 2026-12-23: the depth follows the amount of changes, and the old docs are not urgent but worth checking little
by little.

### It ends and does not stay open
The session fixes trivial problems in a worktree, writes every other problem as an item file (local, in the
project's docs folder, one file per item with a status line) and ends with one report to the Lead. Trivial means a docs
edit with no change of meaning; a change of rule wording is never trivial there, so it bumps no plugin version, but a
broken link, path or anchor in a rule file that only needs its target corrected is. An item that waits on you or on an
outside event says what it waits for, and the report lists the items left open for over a week, so the Lead raises
them again; whoever finishes an item's work closes its file in the same step. A run
that ended without recording itself is tried again once a day.
Why: owner, 2026-11-22: the session finishes and leaves the items open, to be fixed separately, so no session
stays open.

### Rule text goes to the retro
A finding that would change rule text (a rule in two homes, a clash, a stale rule, a rule that disagrees with the code,
a term to avoid in a skill or agent) is not a docs item: it goes to the retro, which fixes it in its next run
([Fix agent problems in the retro](fix-agent-problems-in-the-retro.md), «Three layers»). What the retro,
the cleanup and the project's own sessions each keep is set there too. A project with no retro keeps
it as a docs item. The audit checks every kind of content the documentation standard names.
Why: owner, 2026-12-13 («Discuss: Ретро і прибирання документів»): the retro owns all
rule text, the cleanup the rest of the docs.

### Only the important items reach you
An item that changes the product description (`docs/product.md`, an epic, a feature's rules) waits for your answer:
the Lead asks it after the docs session reports. The other items the Lead hands to one task session then. An item
already fixed or rejected is not reopened unless its passage changed.
Why: owner, 2026-11-22: only truly important items are brought up.

## Acceptance criteria
- A project with a lead has had a retro that is merged, and its code changed: within a day a «Docs:» session starts, fixes a wrong link and ends.
- Two weeks pass with no retro and the project's code changed: the docs session starts on its own.
- A project stands untouched, or only its docs changed: no docs session starts, however long it is.
- One code file changed: the run checks the docs that name it and 5 old ones, and the next run takes other old ones.
- The run's findings led to a code fix: that fix alone starts no new run.
- The session finds a rule that contradicts another: it hands it to the retro and does not edit the rule.
- An item left open for over a week shows in the session's report, with what it waits for.
- A task session fixed a docs item but left its file open: the Lead does not merge it.
- After the docs session reports, the Lead asks you only its important items.

## Built in
- `plugins/dev-kit/skills/maintain-project-docs/SKILL.md`
- `plugins/dev-kit/hooks/docs-start.py`
- `plugins/dev-kit/scripts/docs_weekly.py`
- `plugins/dev-kit/bin/dev-kit-docs`
- `plugins/rules-kit/scripts/retro.py`
- `plugins/dev-kit/skills/project-lead/SKILL.md`, `plugins/dev-kit/skills/project-lead/background.md`
- `tools/tests/test_docs_weekly.py`
- `tools/tests/test_retro.py`
