---
name: maintain-project-docs
description: Use when the owner asks for documentation maintenance or a docs audit, or when the background session «Docs: <project>» starts (the dev-kit SessionStart hook starts it with "/dev-kit:maintain-project-docs weekly"); not for routine documentation updates within a feature or bug fix.
---

# Maintain project docs

A strict periodic audit of the project docs against the documentation standard: rules kept in two homes,
features that describe a state the code no longer has, stale Known limits, tech files restating business
rules, finished backlog items, ideas already built, finished plans, history in `PROGRESS.md`,
superseded findings, agents' leftovers in the repo.

The audit measures the docs against the `dev-kit:documentation` skill and the project's additions in
`docs/standards/documentation.md` (if it exists); read both first, they are the only statement of the
rules and this skill does not restate them. Apply the language and approval rules in the project's
`CLAUDE.md`. Read the profile section `## maintain-project-docs` of `.claude/dev-kit.md` if it exists; it
adds to these steps and overrides them. The audit may edit any docs, agent rules and skills: docs only
after the owner's yes on the proposed list (step 3; the background run replaces that step, see "Background run"), agent rules and skills by the `edit-rules` slot's skill, whose approver says yes in his place. It never changes code or data, a problem found there
is reported.

## 1. Mechanical part

Run `dev-kit-check-docs --pre-commit` and note
every error, warning and advisory line. Do not repeat by hand what it checks (links, anchors, paths,
epic and feature structure, sizes, unlisted code folders).

## 2. Judgment part

Inspect the working diff first and preserve concurrent edits; use bounded inventories, never a drive
root. For each point below list the exact file and passage.

- **Two homes.** A rule or fact written in more than one place: in two features, in a feature and an
  epic, in a feature and a standard, in `CLAUDE.md` or a skill instead of a link. Keep the home the
  standard names, turn the rest into links.
- **Files nothing links to.** A tech, feature, finding or plan file that no index or other file links to
  (list the files in each folder and grep for each name).
- **Features against the code.** Sample features (the most recently changed code, and the ones with the
  longest Rules) and check each rule and each "Built in" claim against the code. A feature that describes
  a state the code no longer has is rewritten; a decision the code does not follow is a Known limit.
- **Known limits.** One that came true is removed (and its rule corrected if needed); one that no longer
  describes the code is rewritten or removed.
- **Tech files.** A tech file that restates a business rule instead of linking to its feature, a
  `Why:` that belongs to a feature, a stale contract (sample against code).
- **Backlog items.** An item of `BACKLOG.md` whose work is already done is removed; an item no one agreed is
  moved to `IDEAS.md` or dropped after the owner's yes. An "Open" section left in a feature, tech, epic or
  standard file has its items moved to `BACKLOG.md`.
- **Ideas.** An entry of `IDEAS.md` is checked only for its format and for whether it is already built, a
  feature, a backlog item or a plan. Never ask the owner about the future of an idea: the audit is about the docs,
  not about what to build next.
- **Plans.** A plan in `plans/` whose steps are all done is proposed for removal; a plan whose
  facts moved into features is trimmed.
- **Status.** `PROGRESS.md` holding history, a task diary, check evidence or decisions; open questions
  that the docs already answer; "next steps" that are done.
- **Findings.** A finding superseded by a newer result, or contradicted by the current code or pipeline,
  is edited or removed.
- **Names.** Terms in docs, skills and agent files that the glossary lists in "Do not say".
- **Leftovers.** Scratch files, logs, caches, run folders, one-off scripts and untracked files in the
  repo that the work no longer needs; an `ideas-evidence/` file an entry still links is needed (`git status`, bounded folder listings). Durable data is never
  listed for deletion without saying so.

- **The other kinds of the standard** ("Kinds of content" of the `dev-kit:documentation` skill; step 1 already checks
  their form): an `IDEAS.md` entry's content; a finding's claim and consequence; a plan step that is done but not
  marked done; a feature's `State:` against the code; a folder `CLAUDE.md` that holds a contents list instead of
  pointing to the reverse index; a folder `README.md` with a user-visible rule and no link to its feature; names not
  by action; layout or language rules outside the UI standard, platform rules outside the engineering standard; a
  dated log or a closed or archived state in any doc; a deliberate choice with no `Why:`; tech files that do not follow
  the code (a shared tech file for shared code, one per part); check results, hypotheses or declined checks in any
  doc; a plugin change or defect recorded in a project's docs; `docs/standards/` no longer current. Docs outside
  `docs/` count too (plugin docs and `messages.md`, the root `README.md`) for two homes.

Sampling that needs reading many files goes to `dev-kit:reviewer` subagents (opus, from its file), one
bounded set of files per call, each with the standard and the question to check; read the places they
name before putting a finding in the list. Subagents do not edit.

## 3. Propose, wait, edit

State a concrete change list: per item the file, the passage, the proposed change and why,
plus the success criterion (the "Before finishing" rule of the standard). An edit of agent rules or
skills is not on the list: it goes the way of the `edit-rules` slot's skill, with no question. Wait for the owner's
explicit yes before editing the docs; a directly specified edit needs no repeat approval. Deleting a whole file
or discarding unique evidence needs its own explicit yes. Age alone does not prove a claim obsolete:
check it against the code or the evidence.

## 4. Verify and report

After the edits run the check of "Before finishing" in the standard and read the final diff for lost facts, a contradicted rule
or an unintended edit. Report which files changed, what was merged, moved or removed, what stays
uncertain, and the checks actually run. Do not claim a check, status or acceptance that was not run.

## Background run

Started with the argument `weekly`: a dev-kit hook starts the session «Docs: <project>» in the main
checkout of a project with a lead once in two weeks, after the retro («Retro: <project>») then due ended and its branch was
merged, or on its own when no retro ran, and only when the project's work changed since the last run (`dev-kit-docs`, the
docstring of `scripts/docs_weekly.py`). It never asks
the owner and never uses `AskUserQuestion`; it sends its Lead, `L: <project>` (the repo folder name), only one `ГОТОВО`
through the mailbox (`${CLAUDE_PLUGIN_ROOT}/messages.md`, «How it is sent»), plus any message the owner asks for if he writes in its chat
(that file, "On the owner's ask"). Its chat is in English until the owner types there himself (that file, "The chat of a session
that works alone"). It runs steps 1-2 and 4 as above, step 2 within «Scope» below; every "after the owner's
yes" and "proposed" in them becomes an item below, never a wait.

Scope: run `dev-kit-docs scope` first. It prints the docs that belong to what changed since the last run, and a few old
docs no run has checked for the longest time. Why: with no set depth one run read only the last commits and
missed errors months old, the next one read half the project.

- Only the docs of the scope get the points of step 2 that need reading: against the code, Known limits, tech files,
  findings, names, two homes (the other home may be any file), the other kinds of the standard.
- Every run, for the whole project: step 1, files nothing links to, plans, status, backlog items, ideas' format, leftovers,
  and what the standard says of a folder `CLAUDE.md` and `README.md` (`scope` never lists these files).
- When `scope` fails (exit 1), say so in the `ГОТОВО`, do only the whole-project part and do not run `dev-kit-docs done`:
  the run is tried again the next day.
- `dev-kit:reviewer` helpers only when the docs of the changes, without the old ones, are more than 5; fewer you read yourself.

Step 3 becomes:

- **Trivial**, fixed now: a docs edit that changes no meaning (a broken link, path or anchor, a stale "Built in"
  path, a typo, a backlog item whose work the code plainly has, an idea entry's format). Before the first edit call
  `EnterWorktree` (name `docs-<YYYY-MM-DD>`): writes into the main checkout are blocked. A change of rule wording, a
  deleted file and text moved between files are never trivial; a broken link, path or anchor in a rule file that
  only needs its target corrected is. Rule text: `CLAUDE.md` files, `.claude/` rules, skills, agents, a plugin's rule
  files and rule docs (`slots.md`, `messages.md`, `docs/`), `docs/standards/`, the owner's global rules.
- **Rule text**, handed to the retro: a finding that would change rule wording (two homes, a clash, a stale rule, a
  rule that disagrees with the code, a "Do not say" term in a skill or agent) goes to the `retro` slot's skill,
  section «Findings from the docs run», which gives the command; with no `retro` slot, or when it says the file has
  no rule set, it is an open item as below (its fix goes through the `edit-rules` slot); one in `docs/standards/` stays an owner item. `claude-facts.md` is not rule text: a finding there is an open item the
  Manager hands to its single writer.
- **Owner** item (`status: owner`): the change alters what the product description says (`docs/product.md`, an
  epic, a feature's rules). Only these reach the owner, so keep the bar high: a duplicate turned into a link or a fact
  moved to its home changes no rule.
- **Open** item (`status: open`): everything else; the Lead has it fixed later with no owner. A passage in a file the
  run may not touch (another repository, a file outside the docs) that is not rule text is an open item whose
  `waiting:` line names who owns that file.
- Code is never edited: a docs-vs-code mismatch is an open item for a task session.

Each item is one file `docs-items/<key>.md` in the project's docs folder (the folder path is the first line of
`dev-kit-docs items`; its "Docs items" part lists the keys already there; a problem with an existing key updates
that file instead of a new one). An item with status `fixed` or `rejected` is not reopened unless its passage changed
since, so the owner is never asked the same thing twice. The key is a short kebab-case name; the file:

    # <plain name of the problem, at most 6 words>
    - status: owner | open | fixed | rejected
    - seen: <YYYY-MM-DD> | <file and passage>
    - waiting: <YYYY-MM-DD> | <what: an owner question in PROGRESS.md, an outside event, another plan> (optional)
    <Було / Це проблема, бо / Виправлення / Стане, one line each, in Ukrainian: the text the Lead shows the owner>

No other status is used. Whoever parks an item on the owner or an outside event writes its `waiting:` line and removes
it when the item moves.

Then commit the trivial fixes in the worktree, each commit with the trailer line `Docs-run: <YYYY-MM-DD>` (such commits
never start the next run), run `dev-kit-docs done --checked <each doc of the scope you checked>`, and send the Lead one `ГОТОВО` in 3 lines:
state, result (trivial fixes made, open and owner items written, rule findings handed to the retro), what is needed
(merge branch `<branch>`, or nothing to merge, and the items `dev-kit-docs items` marks `old`, each with its
`waiting:` reason, for the Lead to raise again). The session then waits; the Lead closes it.

Why: owner, 2026-11-22 (`docs/features/tidy-the-docs-once-a-week.md` in the plugin repo): docs upkeep runs by itself on the
rules the retro just fixed, ends instead of staying open, and brings the owner only the truly important items.
