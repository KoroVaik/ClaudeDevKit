# The retro finds repeated work across sessions

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
The goal: the retro sees how and why the agents work as they do across all sessions, and turns each step they repeat
again and again into a script that runs by itself or into work for a cheaper helper. Today only the foundation is built:
the retro knows whether each change it made helped. The search for repeats is agreed and not built ("Known limits").

## Rules
### The retro first knows whether each of its changes helped
Before any new search, the retro learns to tell whether each change it made helped: every item is linked to the
rule edit or the build made for it, a problem that comes back after its fix is counted against that fix, and each
change gets a before/after figure (cost of that kind of work and its quality signals) once enough sessions have met
it. Every other point of this feature rests on it.
Why: owner, 2026-12-17: «Треба спершу пофіксити саме фіксання проблем і перевірку, що проблема дійсно пофіксилась».
Of 109 tasks the retro had handed on, only 2 could be traced to what was built.

### A build is tied to its retro item
A Manager's commits for a handed item carry `Retro-Item: <set>/<key>`, and the retro ties them to the item once they are
on main. A handed task with no build after 7 days is listed once, and the Lead starts it again.

### A change is judged by numbers from 10 sessions
For each fixed item the retro counts the problems of the same kind and place that came after the fix (at a tool, only
those with the same cause), and compares
problems and cost per session before and after it. The verdict comes from 10 sessions after the fix: better only when
problems per session dropped and no quality sign got worse. A change that is not better is
reverted with no owner ask: a rule edit by the retro itself, a build by a Manager on a revert `task:` line.
- Only the cost per session rose, by more than 10%: no revert by the number alone. The retro looks by itself whether the
  work the change touched grew; if so, the change is not better. A change meant to save tokens is not better at once.
- No problem before and none after: nothing to compare, so no revert, unless a quality sign got worse.
Why: the cost is that of whole sessions, so other work moves it; on 2026-12-25 five changes were wrongly read as not better.

### The figure shows how good the work was
Beside problems and cost the figure shows three quality signs of the same sessions: failed test runs, the owner's
correcting messages, and bugs found after a task was accepted. Scripts take them from records that exist already, with no
model turns. A sign speaks against a change only when it rose more than chance explains, with at least 5 sessions that
have it on each side; the verdict then names it.
Why: fewer problems for less money is no gain when the work itself got worse.

### A bug after acceptance needs proof in the code
A bug fix made at most 14 days after a task was accepted counts against it only when more than half of the code lines it
changed or removed were written by that task. The same file alone proves nothing, since many tasks touch it.

### A problem that returns after `worked` reopens the check
An item already judged `worked` is checked again when a problem of its kind and place comes after that verdict, and the
retro gives it a new verdict. With no return it stays `worked` and is not listed.

### Known limits
What the numbers do not show yet:
- The cost is the mean cost of the whole sessions, not of the kind of work the change targets.
- Few bugs after acceptance are found: a fix that only adds lines, or a task merged without a fast-forward, is missed.
  The newest tasks had less time for a bug to show, so this sign can miss a loss.
- A test run whose result line never reached the session is not counted.
- Test runs alone wrongly say "worse" in about 1% of cases at 10 sessions a side, and in up to 5.5% at 5 a side.
- A rule that makes agents write a failing test first raises the share of failed runs with no loss of quality.
- A bug may rest on only 2-3 changed lines.
- Reviewer verdicts are not kept: their answers are free text in many shapes, and a script cannot tell the verdict
  reliably. The projects' own logs and feedback files are not read either: they name no session or task.
- An item with no linked problems gets no before/after figure.

Agreed by the owner on 2026-12-17 and not built, in this build order; the steps and their facts are in "Owner's approval"
of the [discussion](../../plans/discuss-retro-architecture.md), which numbers them differently:

2. **The retro's own cost is judged like any other work (agreed, not built).**
3. **The largest measured costs are cut (agreed, not built):** cold cache, the Zhratva catalogue work, turns where an
   agent wakes by itself and does nothing.
   Why this order, exact figures before savings: owner, «Окей»; the details are left to the building sessions: «Зараз ти
   фактично сам вирішуєш, як це буде відбуватися».
4. **Every kind of work is judged for cost and quality together (agreed, not built).** Every kind of token-spending work
   (owner talks, Lead and Manager turns, turns where an agent wakes by itself, helpers of every type, background
   sessions, the retro itself) gets both a cost figure and quality signals, weighed together in one view per kind.
   Why: owner: «має бути і якісно, і кількісно ... треба йти до хорошої якості за менших витрат».
5. **Repeats across all sessions are found and built (agreed, not built; comes with point 4).**
   - Each run looks across all sessions since the last one for steps that repeat in many of them: the same tool call, the
     same helper brief, and reading or searching the main model does itself where the helpers rule gives it to a cheaper
     helper. For each repeat over a threshold it picks the cheapest fix: a script or hook that does the step by itself,
     or the step moved to a cheaper helper or model.
     Why: owner: «покриті всі взаємодії ... але немає покриття того, як і чому ці всі агенти так взаємодіють».
   - Each fix goes out as a `task:` line, and the Lead starts a Manager for it with no owner ask. It stays only when the
     repeat or its spend dropped and no quality sign got worse (more problems, rework); otherwise it is reverted the
     same way, with no owner ask. Why: owner, «Все вірно»: the change is checked by numbers and he is not distracted;
     «пробувати і якщо стало краще, залишати».
   - Repeats across projects are handled only by the ClaudeDevKit retro.
   - Found repeats and what was done with them reach the owner only when he asks what the retro did; no new message to
     him. Why: owner, «Так».
6. **Cheap checks narrow what no signal covers (agreed, not built; last).** A few results judged only by eye (texts, a
   game's look) are compared each week with the owner's past edits; a few random helper answers are re-checked each week
   by a second helper; file changes no agent made right after an agent's change are found as a sign of a silent fix by
   hand. The rest stays with the owner's own reaction.
   Why: owner, «Так» to adding them after the big costs.

## Acceptance criteria
- A Manager's commit with `Retro-Item: <set>/<key>` reaches main: the next retro run shows that item as fixed by that
  commit, and a second run adds nothing (A build is tied to its retro item).
- A handed task has no build for more than 7 days: the Lead hears of it once, not on every run (A build is tied to its
  retro item).
- A problem of a linked kind and place comes back after the fix: the check counts it for that fix, for a project's own
  item only from that project's sessions (A change is judged by
  numbers from 10 sessions).
- A problem of a linked kind and place comes back after the item got `worked`: the check lists the item as returned (A
  problem that returns after `worked` reopens the check).
- Fewer than 10 sessions met the fix: the check says `not met yet` and gives no verdict (A change is judged by numbers
  from 10 sessions).
- Problems and cost dropped but far more test runs failed: the verdict is `not better (worse: failed test runs)` (The
  figure shows how good the work was).
- Problems per session dropped but the cost per session rose by 20%: the verdict is `better, but the cost per session
  rose: check by hand`, and nothing is reverted by it alone; for a change meant to save it is `not better`, and the change is
  reverted with no question to the owner (A change is judged by numbers from 10 sessions).
- No problem in the 10 sessions before and none in the 10 after: the verdict is `nothing to compare`, or `not better
  (worse: ...)` when a quality sign got worse (A change is judged by numbers from 10 sessions).

## Built in
- `plugins/rules-kit/scripts/fixes.py`: the commits tied to items, the handed tasks with no build, the count of returned
  problems (`returns:`), the before/after figure (`figure:`) and its verdict.
- `plugins/rules-kit/scripts/retro_items.py` and `plugins/rules-kit/scripts/retro_checks.py`: the commands `rules-kit link` and `rules-kit check`; `plugins/rules-kit/scripts/retro.py`
  runs them.
- `plugins/rules-kit/scripts/later_bugs.py`: the bugs fixed after a task was accepted (run by `rules-kit link`).
- `plugins/dev-kit/scripts/records/quality.py`, `plugins/dev-kit/scripts/records/sources.py`: the test runs and the
  owner's correcting messages in the store.
- `plugins/rules-kit/skills/retro/SKILL.md`: the run of both commands (step 1), what a verdict leads to (step 3), the
  revert (step 5), and the Lead's part for `task:` and `unbuilt:` lines.
- `plugins/dev-kit/skills/project-lead/SKILL.md` ("Start a Manager"): passes the `Retro-Item` line on to the Manager.
- Tests: `tools/tests/test_fix_impact.py`, `tools/tests/test_records_derive.py`, `tools/tests/test_records_sources.py`.
