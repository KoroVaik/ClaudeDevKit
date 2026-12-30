---
name: edit-rules
description: Use when rule text is about to change - a `CLAUDE.md`, `.claude/` rules or the dev-kit profile, a skill, an agent file, `slots.md`, a rule doc, the owner's global rules and docs, or a memory or infra note and its index line - whether the edit comes from a task, a bug fix, a process-mistake fix, a backlog entry or the owner's own request.
---

# Edit rules

Rules are read by agents that load several rule files at once. A rule written twice drifts, and two rules
that disagree make the agent pick one at random. This skill keeps every rule edit to one home and no clash.
Agent rules are approved by `rules-kit:approver`, not by the owner (step 3). Feature rules in product docs follow that skill's "Review" instead.

A session outside the plugin repo does not edit the plugins or the owner's global rules itself; it passes the
change on (`dev-kit:manager`, "A change to the plugins themselves").

dev-kit names this skill only as the `edit-rules` slot's skill (`slots.md` of this plugin), its rule reviewer as
"the rule reviewer of the edit-rules slot" (`rules-kit:rule-reviewer`) and its approver as "the approver of the edit-rules slot"
(`rules-kit:approver`).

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
  the new rule as a named exception to the one it overrides. Otherwise write which rule wins and why; the approver settles it (step 6).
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

## 3. State the idea

Write for the approver, in the task file or a scratchpad: the case (what happened, the owner's words verbatim when he spoke), the idea
as one plain line per change of behaviour (not per file), and the step-2 list. A duplicate or conflict that changes the idea (a rule
moved, another rule given way) is part of that line. The owner is not asked; what he sees and when: agent-kit's "Rule edits".

Still asked of him, before the edit: the parts agent-kit's "Rule edits" lists under "Still asked". Split a mixed edit: the rest goes on
now, that part waits for his yes (a Manager asks its Lead).

A «Retro:» session's fix skips this step and step 6: `rules-kit:retro`, step 4, has its own approval and a replay on past sessions.

## 4. Edit

Make the smallest edit in the chosen home: reword an existing sentence before adding one, and replace
restatements with a link. Keep the target's conventions (its language). A rule keeps at most one short
reason sentence (`Why: <reason>`); the owner's words and the date go into the commit message, never the rule
(the agent-kit quotes hook refuses a dated owner quote in a rule file when `dated_quotes_check` is on). A `dev-kit:coder` or `dev-kit:mechanical-editor` applying the edit reports any other place in the touched
files that now repeats or contradicts it (their agent files). A typo or broken link with no change of meaning skips steps 3 and 6. The edit is a commit of its own, never mixed with
the task's work, so that it lands at once and an undo is exact.

## 5. Re-check

- Re-read every changed section whole.
- Every path, skill, agent and section the edit names exists (Grep).
- Grep the old wording again: no restatement is left behind.
- A note and its index line say the same thing.
- Run the repo's lint or docs check if it has one (`python -X utf8 tools/lint.py` in the plugin repo).

## 6. Approval

One `rules-kit:approver` gets the step-3 text, the diff and the read set; it is the review too. Pass `model: sonnet`, or, when this session itself runs
on Sonnet, no model (its file's opus): the approver is never the writer's model. The brief never says which answer you want.
- `approve`: land it. A `gap:` line under it is added first when it is one sentence within the idea, with no second approval; else it is left.
- `reject: <why>`: mend the edit once and send it to a fresh approver. After a second reject drop it (agent-kit's "Rule edits", step 5).
- `reject: ask the owner: <part>`: split that part off, as step 3 says.

Land it at once, before the task's other work: merge the edit's commit by the project's usual way. A session with other unfinished work makes the edit on a branch of its own off main (a throwaway worktree).
A Manager whose task is the edit hands it in as its task. A «Discuss:» or «Design:» session sends its Lead the part letter (dev-kit's `messages.md`, `ДО ВІДОМА`, «Частина готова») and
waits in the background until `git merge-base --is-ancestor <commit> main` holds. Only when it is on main does
the owner see the changed-rule line, in the turn that finds it there, and does step 7 run.

After the approval, an edit of the owner's global rules (`CLAUDE.md` and `docs/` in the owner's `.claude`
folder) is committed in that folder's local git repo, when it is one (no remote, no push), with the
reason in the message: the incident or the owner's decision, with the owner's words and the date (the rule
keeps only its short reason, step 4). Why: without that history nobody could say why a global rule exists.

## 7. Check item

An edit outside git (a memory or infra note) has no commit: its old text goes into the process notes before the edit, and this step is skipped. Once the edit is on main (the global folder: committed), with the hash it has there, run in Bash `rules-kit change
--project <the project root> --file <each edited file> --commit <hash>` with the texts of the change (below), `--saves
<estimated % of the weekly limit saved a week>` and `--visible` (it changes what the owner sees or does) where they
fit, `--asked` when the owner's own remark or request caused the edit and he sees its changed-rule line (the report then leaves it
out; never with `--item`; an edit the session thought of itself goes without it, so the report shows it), and `--item <key> --set <set>` (both from the task's `(item <set>/<key>)`) when the edit
builds a finding the retro handed over. Such a commit also carries the trailer line `Retro-Item: <set>/<key>`
(`rules-kit link` ties it to the item). The retro then checks the edit in later sessions and, without `--asked`, lists
it in its report once a reviewer judged it worked. When the edit answers a problem the store of records holds, name it: `--problem <key>`, or
`--kind <kind> --place <place>` for the newest one there (`dev-kit-records sql "SELECT key, kind, place, detail FROM problems WHERE
session_id = '<id>'"`; a problem at a tool only by its key; the command says when it did not take it). A script then sees whether that
problem comes back; an edit with none is mostly closed unchecked. A «Retro:» fix skips this: `rules-kit fixed` records it. `rules-kit change --item`
closes an item of kind `repeat` with no later check. Why: every other rule edit, not only the retro's, is checked
(`docs/features/fix-agent-problems-in-the-retro.md` of the plugin repo).

The command prints the item's key: keep it, an undo needs it.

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

## Undo: the owner's «поверни»

Any session he says it in does it, by agent-kit's `docs/process-mistakes.md`, "Undo" (which edit is meant: its step 1). The key: step 7's, else
`rules-kit list` (its part "Rule edits of sessions").
1. In a worktree of the project (the global folder: in place) run `rules-kit revert --item <key> --owner`. It takes out only that
   edit's lines, commits `rule-undo: <set>/<key>` and closes the item: no second try. It names the other files of the edit's commit: put
   back by hand what belongs to that rule (a hook, a test).
2. Exit code 4, a conflict: nothing was changed. Take the change out by hand, let a `rules-kit:approver` check that only it is gone, commit it with
   the subject `rule-undo: <set>/<key>`, then `rules-kit revert --item <key> --owner --commit <hash>`.
3. A plugin gets a new version, never the old number. Land it as step 6 says, then write agent-kit's undone line.
4. No item (an edit older than the check items, or one not recorded): a reverse edit from git.
A change of the retro goes its own way (`rules-kit:retro`, "The Lead's part"). A rule that lives in another project: pass his word on to its Lead (for the plugins and the global rules, `L: ClaudeDevKit`) as
his own ask, and say so in one line.

Why: one commit once wrote a rule into several files although one shared file held it for all; the next
rewording missed a copy, which then contradicted it.
