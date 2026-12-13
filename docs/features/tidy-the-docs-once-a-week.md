# Tidy the docs once a week

Epic: [Keep docs and tests in order](../epics/keep-docs-and-tests-in-order.md)

## Purpose
The docs of every project with a lead are audited against the documentation standard once a week by a background
session that fixes the trivial problems itself, leaves the rest as items and ends, so you answer only what is
really yours.

## Rules
### One run a week, on the freshly fixed rules
Once a week, after the project's retro session has ended and its branch is merged (or 48 hours after it), a
background session «Docs: <project>» runs `dev-kit:maintain-project-docs` in its weekly mode. With no retro
that week it starts on its own after 7 days. A SessionStart hook of dev-kit starts it (it reads the retro's run
file in the rules-kit folder to wait for the retro and its merge); there is no PC Service task and no scheduled task. It runs for every project that has a lead.
Why: owner, 2026-11-22: run the docs upkeep after the retro, so it uses the updated rules, and by itself, not by hand.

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
([Fix agent problems in the retro](fix-agent-problems-in-the-retro.md), «Three layers»). A project with no retro keeps
it as a docs item. The three layers: the retro keeps the rules, the cleanup keeps each project's docs and everything
that points somewhere (a broken link or path in a rule file included), and the project's own sessions keep its
logic: the cleanup never edits code, and a docs-vs-code mismatch becomes an item for a task session. The audit checks
every kind of content the documentation standard names.
Why: owner, 2026-12-13 («Discuss: Ретро і прибирання документів», `plans/discuss-retro-docs.md`): the retro owns all
rule text, the cleanup the rest of the docs.

### Only the important items reach you
An item that changes the product description (`docs/product.md`, an epic, a feature's rules) waits for your answer:
the Lead asks it after the docs session reports. The other items the Lead hands to one task session then. An item
already fixed or rejected is not reopened unless its passage changed.
Why: owner, 2026-11-22: only truly important items are brought up.

## Acceptance criteria
- A project with a lead has had a retro that is merged: within a day a «Docs:» session starts, fixes a wrong link and ends.
- A week passes with no retro: the docs session starts on its own.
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
