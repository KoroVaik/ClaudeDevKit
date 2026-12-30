---
name: edit-rules
description: Use when rule text is about to change - a `CLAUDE.md`, `.claude/` rules or the dev-kit profile, a skill, an agent file, `slots.md`, a rule doc, the owner's global rules and docs, or a memory or infra note and its index line - whether the edit comes from a task, a bug fix, a process-mistake fix, a backlog entry or the owner's own request.
---

# Edit rules

Rules are read by agents that load several rule files at once. A rule written twice drifts, and two rules
that disagree make the agent pick one at random. This skill keeps every rule edit to one home and no clash.
It does not change who approves an edit: agent rules still need the owner's yes ("Agent rules" in
`dev-kit:documentation`), except a «Retro:» session's fix (step 3). Feature rules in product docs follow that skill's "Review" instead.

A session outside the plugin repo does not edit the plugins or the owner's global rules itself; it passes the
change on (`dev-kit:manager`, "A change to the plugins themselves").

dev-kit names this skill only as the `edit-rules` slot's skill (`slots.md` of this plugin), and its rule reviewer as
"the rule reviewer of the edit-rules slot": that is `rules-kit:rule-reviewer`.

The session that owns the edit runs the steps (a Lead, a Manager or a «Retro:» session); a subagent cannot run a skill. A
`dev-kit:coder` or `dev-kit:mechanical-editor` may apply the edit from a brief that carries the step-3 list.

## 1. Read set

Read the target file whole, then, in every rule file that loads with it or that it points to (those that
exist), the parts on the same topic:

- a skill: the project's `CLAUDE.md`, the profile `.claude/dev-kit.md`, `slots.md`, the skills that route to it
  and the skills and agents it hands work to;
- an agent file: the skills that brief it and the profile section for it;
- a `CLAUDE.md` or the owner's global rules: the files it says to read before an action;
- a memory or infra note: its index line and the notes it links.

Then Grep the key words of the new rule (and of the old wording, for a change) across the whole rule set:
plugins, `CLAUDE.md` files, `README.md`, the profile. A user-facing doc that restates a rule counts. Over
about 100 lines in total, a `rules-kit:rule-reviewer` (sonnet) does this sweep and returns the places with
`file:line`.

## 2. Find

List, with `file:line`:

- **Duplicates**: the same instruction already written elsewhere. Extend or reword that rule in its home;
  never add a second copy.
- **Conflicts**: a rule that cannot hold together with the new one, or names a different doer or moment.
  Where a rule already says which wins (the owner's global rules, a profile over a plugin default), write
  the new rule as a named exception to the one it overrides. Otherwise stop and ask the owner (a Manager asks the Lead).
- **Restatements**: other files that repeat the old wording; they change with it or become a link.
- **Home**: the narrowest file that loads for every reader that needs the rule - one skill step before a
  skill's general section, a skill before `slots.md` or a shared doc, those before `CLAUDE.md`, the owner's
  global rules only for a ban that must hold at once. A rule several skills need lives in the shared file
  they all load; the skills link to it.
- **Readers**: every other session role, skill or program (hook, script) that must act on or knows about the rule.
  Each gets one line at the step where it matters, in the file it opens: «X is set in <file>, section Y»; the rule
  text is never copied there. Inside one plugin, or inside the owner's global rules, hints go both ways. Between
  plugins a hint or link goes only from the add-on to the base it depends on; where a base needs an add-on's
  behaviour it uses a slot or a neutral wording that names no add-on. The owner's global rules are the base of
  all: they name no plugin, skill, agent or plugin file. Why: one change touched about a dozen files, and a
  Manager lacked a rule kept only in the Lead's skill.

## 3. Propose

Show the owner one plain line per change of behaviour (not per file) on what will behave differently, naming in plain words where the rule will live (the step-2 home: the project's rules,
a plugin's rules or the owner's global rules) and whether it is a direct edit or an entry in another project's backlog,
with the short example of the result that agent-kit's "Rule edits" asks for.
The owner approves the idea; the exact wording goes to the owner only on request. A
duplicate or conflict that changes the idea (a rule moved, another rule given way) is part of that line.
The full list with the wording stays in the task file or a scratchpad for the agents.

Exception: a fix of a «Retro:» session skips this step and step 6: the `rules-kit:approver` and the replay on past
sessions replace the owner's yes and the review (`rules-kit:retro`, step 4).

## 4. Edit

Make the smallest edit in the chosen home: reword an existing sentence before adding one, and replace
restatements with a link. Keep the target's conventions (its language). A rule keeps at most one short
reason sentence (`Why: <reason>`); the owner's words and the date go into the commit message, never the rule
(the agent-kit quotes hook refuses a dated owner quote in a rule file when `dated_quotes_check` is on). A `dev-kit:coder` or `dev-kit:mechanical-editor` applying the edit reports any other place in the touched
files that now repeats or contradicts it (their agent files). A typo or broken link with no change of meaning skips step 3 and the review.

## 5. Re-check

- Re-read every changed section whole.
- Every path, skill, agent and section the edit names exists (Grep).
- Grep the old wording again: no restatement is left behind.
- A note and its index line say the same thing.
- Run the repo's lint or docs check if it has one (`python -X utf8 tools/lint.py` in the plugin repo).

## 6. Review

A `rules-kit:rule-reviewer` (sonnet) gets the diff, the read set, the step-2 list and the approved idea line. It
checks for a duplicate, a conflict or a stale restatement left, a broken pointer, a reader left without its
hint, a link from a base plugin (or the owner's global rules) to an add-on, a rule that catches only the case that
triggered it, and wording that says more, less or other than the approved idea. Fix its confirmed findings; a change of the idea goes back to
step 3.

After the review, an edit of the owner's global rules (`CLAUDE.md` and `docs/` in the owner's `.claude`
folder) is committed in that folder's local git repo, when it is one (no remote, no push), with the
reason in the message: the incident or the owner's decision, with the owner's words and the date (the rule
keeps only its short reason, step 4). Why: without that history nobody could say why a global rule exists.

## 7. Check item

Once the edit is committed (a plain project, a plugin branch or the global folder), run in Bash `rules-kit change
--project <the project root> --file <each edited file> --commit <hash>` with the texts of the change (below), `--saves
<estimated % of the weekly limit saved a week>` and `--visible` (it changes what the owner sees or does) where they
fit, `--asked` when the owner's own remark or request caused the edit and he said yes to it (the report then leaves it
out; never with `--item`), and `--item <key> --set <set>` (both from the task's `(item <set>/<key>)`) when the edit
builds a finding the retro handed over. Such a commit also carries the trailer line `Retro-Item: <set>/<key>`
(`rules-kit link` ties it to the item). The retro then checks the edit in later sessions and, without `--asked`, lists
it in its report once it worked. A «Retro:» fix skips this: `rules-kit fixed` records it. `rules-kit change --item`
closes an item of kind `repeat` with no later check. Why: every other rule edit, not only the retro's, is checked
(`docs/features/fix-agent-problems-in-the-retro.md` of the plugin repo).

The texts of a change are what the owner reads in the report, so they are in plain Ukrainian, with no file names, rule
names or inner mechanism in the first four:
- `--title`: 2-5 words naming the problem («Незрозумілі питання»);
- `--where`: who works differently now («Lead», «сесії «Discuss:»», «усі сесії»);
- `--why`, shown as «Причина»: what happened to the owner, one or two short sentences («сесії ставили тобі питання
  складними словами, і ти відповідав «Не зрозумів»», never «правило про прості слова ігнорувалось»);
- `--change`, shown as «Рішення»: what is different now, one short sentence;
- for a change that is `--visible` or saves at least 3%, the folded details too: `--case` (the real case: date, session,
  the owner's words; left out when not found, never invented), `--details` (the change more fully), `--what-fixed`
  (which skill, agent, command or hook, and whose).

Why: one commit once wrote a rule into several files although one shared file held it for all; the next
rewording missed a copy, which then contradicted it.
