# Discuss: how the retro looks at the plugin architecture itself

Status: talk closed 2026-12-17; the owner approved the short plan («Добре, затверджую»). Next: a new build session started by the Lead, from «Owner's approval» steps 1-6 in order.

Owner words (2026-12-17, verbatim): «Запусти обговорення того, як ретро аналізує архітектуру самого плагіна. Тобто, чи шукаються якісь паттерни поведінки, які повторюються, які можна автоматизувати або винести окремо в дешевші сабагенти і так далі.»

What exists now (read before the talk): the retro skill `plugins/rules-kit/skills/retro/SKILL.md` and `docs/features/fix-agent-problems-in-the-retro.md`; the retro already reads helper transcripts for repeated and failed calls and can emit `task:` lines for hooks and scripts (2026-12-17 run gave three).

Feature file: write `docs/features/retro-finds-patterns.md` once the talk settles what the owner gets.

## Talk so far

- 2026-12-17, owner confirmed the direction: the retro looks across all sessions for the same steps agents repeat again and again, and for each proposes to give it to a script that runs by itself or to a cheaper helper. Owner words: «покриті всі взаємодії ... але немає покриття того, як і чому ці всі агенти так взаємодіють».
- Checked now: repeats are counted only inside one run (`plugins/rules-kit/scripts/retro.py:322-326`); across sessions only problems of one kind are grouped. The store's `tool_calls.input_hash` already shows cross-session repeats: in 14 days the jargon notes file was read 234 times in 98 sessions, the global rules file 64 times in 47. `helpers.description_hash` and `messages` usage columns would also support repeated briefs and cost per step kind; no retro step queries them.
- Today a `task:` line from the retro becomes a Manager with no owner ask (`plugins/rules-kit/skills/retro/SKILL.md:315-320`).
- 2026-12-17, owner «Все вірно» to: a found repeat goes to build (script or helper) with no owner yes, the same way `task:` lines go now; the change is then checked by numbers.
- 2026-12-17, owner «Так»: found repeats and what was done with them are shown to the owner only on his ask, like the rest of the retro's work.

## Agreed points (for the builders)

1. A new retro step looks across all sessions of the project since the last run (not inside one run) for steps that repeat: the same tool call (`tool_calls.input_hash`) in many sessions, the same helper brief (`helpers.description_hash`), and main-model reading or searching that the helpers rule gives to a cheaper helper (`messages.model`, `tool_calls.result_chars`).
2. For each repeat over a threshold it decides the cheapest fix: a script or hook that runs by itself (for example inject a file read in most sessions at start), or the step moved to a cheaper helper or model.
3. Each fix goes out as a `task:` line, the same path as today: the Lead starts a Manager with no owner ask.
4. The fix is checked by numbers after it lands (the repeat count or spend of that step drops), through the existing check of earlier fixes; one that did not help is reverted.
5. The owner sees found repeats and their fixes only on his ask (`rules-kit list`); no new message to him.
6. Settled by the session after the closing check (owner's earlier words answer them): repeats across projects (reads of the owner's global files, plugin steps) are found and fixed only by the ClaudeDevKit retro, which already reads every project's sessions for the plugin and global sets; other projects' retros look only at their own rules. A fix of the global set goes with no owner ask, as the retro's global edits do today (through its approver).
7. A fix built from such a `task:` line that the check finds did not help is reverted by another `task:` line, again with no owner ask; the retro never reverts code itself.
8. «Helped» means better, not only cheaper (owner, 2026-12-17: «пробувати і якщо стало краще, залишати»): a step moved to a cheaper helper or model stays only if its spend dropped and no quality sign got worse (more problems, rework or redone steps in that step's sessions); otherwise it is reverted as in point 7.
- 2026-12-17, owner (open): «Я хочу розуміти, що ще ми могли пропустити в плані покриття ретро ... ретро має покривати усі взаємодії, які витрачають токени ... Але також має бути чітке покриття в плані якості роботи. Це не менш важливо.» Coverage map: [retro-coverage-map.md](retro-coverage-map.md) (read only, store not queried). Main gaps shown to the owner: cost and quality never joined per kind of work; Lead and Manager wake-ups have unknown cost and no quality check; most helper types have no check that their result was good or used.
- 2026-12-17, owner (accepted, widens the task): every kind of token-spending work is covered both for cost and for quality, and the two are judged together: «має бути і якісно, і кількісно. Звісно, можуть бути виключення, але все ж таки треба йти до хорошої якості за менших витрат». He asked for a deeper analysis with helpers, other projects included, «щоб мати чітку повну картину, на що впливає ретро, яким чином». Analysis running; results go to `plans/retro-coverage-*.md`.
- 2026-12-17, owner «Так, чудова ідея ... Треба спершу пофіксити саме фіксання проблем і перевірку, що проблема дійсно пофіксилась»: the first step is the foundation (design point 1 in [retro-coverage-design.md](retro-coverage-design.md), section "After the independent review"): every retro item is linked to what was built for it, a problem that comes back after a fix is counted, and each change gets a before/after figure on a minimum sample.
- 2026-12-17, owner «Окей» to the order after the foundation (quality signals kept, then the retro's own cost, then the big costs), and: «Зараз ти фактично сам вирішуєш, як це буде відбуватися ... Я можу надіятися тільки на те, що ти все чітко вивірив». The session decides the build details; every step is checked by numbers and reverted when not better.

## Owner's approval

Approved by the owner 2026-12-17 (no screen). Build in this order; each step lands only after the previous one gives
its numbers. Facts and file:line behind each step: [retro-coverage-design.md](retro-coverage-design.md) and the four
`retro-coverage-*.md` files.

1. **The retro knows whether each change helped (foundation).**
   - Every retro item is linked to what was made for it: the rule commit, or the Manager and its merge for a `task:`
     line (the `(item <set>/<key>)` tag carried into the Manager's records and its merge commit).
   - A problem that comes back after its item's fix is counted against that fix. Check first whether a returning
     problem lands as `new` with no cause key; if it does, match it to fixed items by kind and place; the step 1
     repeats query of the retro (`plugins/rules-kit/skills/retro/SKILL.md:82-85`) also covers fixed causes.
   - Each change gets a before/after figure: spend of the kind of work it targets and that kind's quality signals,
     judged only after a minimum number of sessions met it (not a fixed number of days). Not better -> revert (rule)
     or a revert `task:` line (code), with no owner ask.
   - Handed `task:` lines with no build after a set time are flagged to the Lead once, not left silent.
2. **Quality signals kept in the store.** First: results of test runs (`dev-kit:test-change`) and a bug found after
   acceptance (a fix commit on files of a task accepted within 14 days). Then: owner message levels moved from
   `talk-scores.jsonl` into the store; reviewer verdicts (found problems or not) after a trial on 20 runs shows they
   can be read reliably. Each project's own source after that: Zhratva phone feedback, Prishch scenario and
   look-check results. `task_outcomes` stops being the quality measure (accepted 319 of 321).
3. **The retro's own cost on the same footing.** The retro's spend (sessions and its helpers, the rule-reviewer the
   largest part) is a kind of work with its own cost and quality figures; a saving it claims is measured afterwards.
4. **Big measured costs first.** Reasons of cold cache (about 11% of spend); quality of the Zhratva catalogue work
   (about 23% of spend, no quality check); turns where Lead or Manager wake by themselves and end with no action
   and no message (wake and mail turns about 33%). Standing context (rules loaded each session) only after its
   estimate is checked against real cache reads.
5. **Then:** one view per kind of work (cost and quality together, untyped turns and scheduled runs included);
   repeats across sessions handed to scripts or cheaper helpers (agreed points 1-8 above); experiments that stop
   logging once decided and can show a quality gain, not only a loss.
6. **Narrow what stays uncovered** (owner «Так», 2026-12-17), cheap checks only:
   - work judged by eye (Job texts and daily runs, the look of Prishch): a cheap helper weekly compares a few results
     with the owner's past edits of the same kind; Prishch look-check results go into the store (step 2);
   - whether a helper's answer was right: weekly, a second helper re-checks a few random answers of each helper type
     (a sample, never every answer);
   - silent fixes by hand: find file changes no agent made (no matching Edit/Write in the store's tool calls) soon
     after an agent changed the same file. The Claude trailer in commits cannot serve: in Zhratva 897 of 1207 commits
     in 30 days have none. Whether the store sees every agent edit is not checked; check before building.
Not done: `wake_failed` storms (one day, small cost); more whole-transcript reading on Opus; an LLM grade of every
helper answer.

Stays uncovered after steps 1-5 (told to the owner 2026-12-17; step 6 narrows each of these): work judged only by eye (Job texts and daily runs, the look and feel of Prishch) has no automatic quality signal beyond the owner's reaction; whether a helper's answer was right is known only for reviewers (after the trial) or when its mistake later shows as a problem; bad work the owner silently redoes by hand, with no complaint and no fix commit, leaves no trace.

## Step 1 build (session «retro-fix-impact», started 2026-12-17)

Spend: ~2% of the weekly limit, estimate; API: 0 USD.

Done: `rules-kit link` (trailer `Retro-Item: <set>/<key>` on a Manager's commits ties a handed build to its item;
handed tasks with no build after 7 days are listed once as `unbuilt:` lines, the Lead restarts them); `rules-kit check`
adds `returns:` and `figure:` (problems and `session_overview.units` per session, before vs after, verdict from 10
sessions); `not better` goes to step 5; a handed item's revert is a `task: revert ...` line. Tests: `test_fix_impact`,
full suite and lint pass. First live run: 0 links (no trailers yet), 8 stale handed tasks. Step 2 starts once a few
`figure:` lines leave `not met yet`.
Known limits: a key shared by two sets matches both; `check` reads more transcripts to find the "before" sessions.
