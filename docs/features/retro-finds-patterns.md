# The retro finds repeated work across sessions

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
The retro already reads every session and every helper run, but each one alone: a step repeated inside one run is a
finding, the same step done in a hundred different sessions is not. This feature lets the retro see how and why the
agents work as they do across all sessions, and turn each step they repeat again and again into a script that runs by
itself or into work for a cheaper helper. Discussion: [plans/discuss-retro-architecture.md](../../plans/discuss-retro-architecture.md).

## Rules
### Accepted product rule: the retro looks for repeats across all sessions
Each retro run looks across all sessions since its last run for steps that repeat in many of them: the same tool call,
the same helper brief, and reading or searching the main model does itself where the helpers rule gives it to a
cheaper helper. For each repeat over a threshold it picks the cheapest fix: a script or hook that does the step by
itself, or the step moved to a cheaper helper or model.
Why: owner, 2026-12-17: «покриті всі взаємодії ... але немає покриття того, як і чому ці всі агенти так
взаємодіють». Checked the same day: the store already holds the data; in 14 days one notes file was read 234 times in
98 sessions.

### Accepted product rule: a found repeat is built with no owner ask
Each fix goes out as a `task:` line like the retro's other script tasks; the Lead starts a Manager for it with no
owner ask. The fix is then checked by numbers through the retro's check of earlier fixes: it stays only when the
repeat or its spend dropped and no quality sign got worse (more problems, rework); otherwise it is reverted the same
way, with no owner ask. Repeats across projects are handled only by the ClaudeDevKit retro.
Why: owner, 2026-12-17, «Все вірно» to building with no ask: the change is checked by numbers and he is not
distracted; and «пробувати і якщо стало краще, залишати».

### Accepted product rule: shown to the owner only on his ask
Found repeats and what was done with them reach the owner only when he asks what the retro did, as the rest of its
work does; no new message to him.
Why: owner, 2026-12-17, «Так».

### Accepted product rule: the retro first knows whether each of its changes helped
Before any new search, the retro learns to tell whether each change it made helped: every item is linked to the
rule edit or the build made for it, a problem that comes back after its fix is counted against that fix, and each
change gets a before/after figure (cost of that kind of work and its quality signals) once enough sessions have met
it. Every other point of this feature rests on it.
Why: owner, 2026-12-17: «Треба спершу пофіксити саме фіксання проблем і перевірку, що проблема дійсно пофіксилась».
Checked the same day: of 109 tasks the retro handed on, only 2 could be traced to what was built.
Built (step 1): a Manager's commits for a handed item carry `Retro-Item: <set>/<key>`; `rules-kit link` ties them to
the item and lists handed tasks with no build after 7 days once (the Lead restarts them); `rules-kit check` prints the
problems of the item's kind and place after the fix and a before/after figure (problems and cost per session, judged
from 10 sessions; an item with no linked problems gets no figure); `not better` is reverted like `did not work` (a built item by a revert `task:` line).

### Accepted product rule: every kind of work is judged for cost and quality together
Every kind of token-spending work (owner talks, Lead and Manager turns, turns where an agent wakes by itself,
helpers of every type, background sessions, the retro itself) gets both a cost figure and quality signals, and the
retro weighs them together.
Why: owner, 2026-12-17: «має бути і якісно, і кількісно ... треба йти до хорошої якості за менших витрат».

### Accepted product rule: built in order, exact figures before savings
After the foundation the work goes in this order: quality signals that are produced today but thrown away (test
results, a bug found after a task was accepted, then owner message levels, reviewer verdicts and each project's own
source) are kept; then the retro's own cost is judged like any other work; then the largest measured costs are cut
(cold cache, the Zhratva catalogue work, turns where an agent wakes by itself and does nothing). Repeats across
sessions and one view per kind of work come after. The steps and their facts: «Owner's approval» in the
[discussion](../../plans/discuss-retro-architecture.md).
Why: owner, 2026-12-17, «Окей» to this order; the details are left to the building sessions: «Зараз ти фактично сам
вирішуєш, як це буде відбуватися».

### Accepted product rule: cheap checks narrow what no signal covers
Last in the order, three cheap sample checks: a few results judged only by eye (texts, a game's look) compared each
week with the owner's past edits; a few random helper answers re-checked each week by a second helper; file changes
no agent made right after an agent's change, found as a sign of a silent fix by hand. The rest stays with the
owner's own reaction.
Why: owner, 2026-12-17, «Так» to adding them after the big costs.
