# Three tasks of the retro of 2026-12-24

The retro may not edit these files or build these itself. Each task has its own commits, each with its trailer line
`Retro-Item: <set>/<key>`. The item files: `~/.claude/rules-kit/sets/<set>/items/<key>.md`.

1. `agent-kit/no-example-after-confusion`: `plugins/agent-kit/rules.md`, "Answering", the point on a user who is lost. Add: "When the user
   did not understand your explanation, explain it again on one concrete example: what they will see and when." Seen on four days
   since 2026-12-15. Join it with what stands there, so the rules do not grow more than this. Through `rules-kit:edit-rules`.
2. `agent-kit/rule-reviewer-rules-weight`: `rules-kit:rule-reviewer` gets the full common rules at each start, though it never talks with the
   owner (about 1.4% of the weekly limit goes to hook context in all, by the retro's table). Add it to the narrow-start experiment
   (`NARROW` in `plugins/agent-kit/hooks/session-line.py`), the way `dev-kit:reviewer` was tested.
3. `spend-kit/coder-compacts-often`: `dev-kit:coder` compacted 42 times in 31 runs on 2026-12-23, at 337-397K of context, never before since
   2026-11-20. The cause is not checked: the model (Opus 5.6 since 2026-12-22) or too big steps
   (`plugins/dev-kit/skills/manager/SKILL.md`, the coder's step size). First look, read-only, which of the two it is. Then one experiment with
   two variants: smaller steps, or an earlier compaction point if the host has such a setting for a subagent (check it in the
   docs, do not guess). What the Lead measured: a fresh coder spends a median of 1.17M units before its first edit, so smaller steps
   cost too (`~/.claude/rules-kit/sets/spend-kit/new/add-2026-12-24-003417-5513ce.md`, or the item).

`c/pause-after-compact` changes `plugins/dev-kit/skills/manager/SKILL.md` in another section now, so keep an edit there small and merge main before
handing in.

Success: the rule line stands; both experiments run by themselves in the existing machinery (`spend-kit experiment`), each with its
end condition and what is compared; the tests cover the changed code; lint is green. An experiment that turns out not worth
its cost is dropped with the figure, and that is a result too.

## Results

1. Done: the rule line stands in agent-kit "Answering", joined with the point on a lost user; `dev-kit:discovery-round` points to it.
2. Dropped before building: the common rules are about 1.6% of a rule reviewer's own units and 0.18% of all helpers';
   showing that saving would take about 110,000 runs per variant.
3. Dropped before building. Cause: the 1M compaction window saved for Opus 5.5 does not carry over to Opus 5.6 (the host's
   is about 400K), and Opus 5.6 coders fill the context four times faster per turn. How much of that speed is the model and how much
   the bigger tasks is not checked. An earlier compaction saves 1.6% at best (300K) and costs 10% more at 200K; a
   fresh coder costs 375K units before its first edit, against 102K for the first turn after a compaction.

Figures of 2 and 3: `docs/findings/model-choice-experiments.md`.

Spend: ~0.2% of the weekly limit, estimate; API: 0 USD
