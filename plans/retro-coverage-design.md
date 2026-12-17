# Retro coverage: cost and quality together - design draft (session, 2026-12-17)

Facts: retro-coverage-map.md, retro-coverage-data.md, retro-coverage-quality.md, retro-coverage-impact.md.

## Ranked changes

1. **Close the loop on the retro's own changes.** Every landed rule fix and every built `task:` line gets a
   before/after figure at about 14 days: spend of the kind of work it targets and that kind's quality signals.
   No effect -> revert (rule) or a revert `task:` (code). Why: 96 of 109 handed tasks have no built record, about
   93% of problem rows carry no cause, savings estimates were never measured (impact file). Reuses the `check`
   step of the retro and spend-kit's rollup. Risk: small samples; needs a minimum count before a verdict.
2. **Stop throwing away quality signals.** Store rows for: test results of `test-change`, reviewer verdicts
   (problems found or not, via a SubagentStop hook), merge-check results, reverted commits, and a bug found
   after acceptance (a fix commit on files of a task accepted within 14 days). These replace `task_outcomes`,
   which is "accepted" 319 of 321 times. Risk: hook noise; start with tests and bug-after-acceptance.
3. **One scorecard per kind of work.** Per session kind (Lead, Manager, Discuss, Retro, Docs, catalogue, P:) and per
   helper type: share of spend and quality signals per run, weekly. The retro picks the worst cost-to-quality
   pair, not only the biggest consumer. Data: spend rollup + problems + the rows of point 2.
4. **The big costs nobody judges first.** Wake and mail turns are about 33% of spend (owner turns about 20%):
   a turn that ended with no action and no message is waste. Standing context (rules loaded each session) is
   likely the largest single cost: find rule text never used and loaded everywhere. Plus `wake_failed` retry
   storms (528 rows). Data: `turns.wakeup_source/turn_origin`, `context_loads`, `problems`.
5. **Repeats across sessions** (agreed): `tool_calls.input_hash`, `helpers.description_hash`, main-model reading.
6. **Experiments judge quality by more than complaints:** add test failures, reviewer-found problems and
   bug-after-acceptance to the experiment's quality check (today only re-asks and failed checks per run).
7. **Each project's own quality source into the store:** Zhratva phone feedback items, Prishch scenario and
   look-check results in `Logs/`, Job daily runs (no owner message to score).

## Not to do
- More whole-transcript reading on Opus: the retro already costs 3-8% of the weekly limit, helpers 59% of it.
- An LLM grade of every helper answer: costly; use the cheap signals of point 2 first.
- Per-kind trends on data before 2026-12-02: most old spend has no session kind.

## After the independent review (dev-kit:reviewer, opus, 2026-12-17)

Ranking used in the talk (measured before estimated, data before scorecards):
1. **Know whether each change helped** (foundation): link every retro item to the task that built it (only 2 of 109
   handed items can be traced today), count problems that come back after a fix (step 1 query reads only
   `status IN ('new','known')`, SKILL.md:84; whether a returning problem lands as `new` is not checked), and a
   before/after figure with a minimum sample, not a fixed 14 days.
2. **Keep the quality signals now thrown away**: test results, bug found after acceptance first; reviewer verdicts
   after a trial on 20 runs; owner levels from `talk-scores.jsonl` into the store.
3. **The retro's own cost on the same scorecard** (3-8% of the weekly limit, rule-reviewer about a third of it, savings
   never measured).
4. **Measured big costs**: `cold_cache` (about 11% of spend, known reasons), catalogue work in Zhratva (23%, no quality
   check), wake and mail turns (33%); standing context only after its estimate is checked against cache reads.
5. Scorecard per kind of work (untyped turns 17.6% and scheduled runs included), repeats across sessions, experiments
   that stop logging after a decision and can show a quality gain.
Dropped: `wake_failed` storms (one day, small cost).
