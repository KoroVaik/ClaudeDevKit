# Does our full process earn its cost

Status: agreed with the owner 2026-12-31, done.

## Owner's words

To «Ціна нашого процесу: невідомо, чи окупаються помічники й перевірки в середніх задачах. Переробити 10 готових задач з ними й без них і порівняти (~4% тижневого ліміту)?» he answered on 2026-12-31: «Ну давай».
Before it he was told: a yes starts only the comparison and does not change how the sessions work.

## Why

The goal of the project: the same quality of work for less of the weekly limit ([product](../docs/product.md)). Today only small tasks skip the chains and helpers (`plugins/dev-kit/skills/manager/SKILL.md`, "Size check first");
whether the full process earns its cost on medium tasks was never measured. An outside test points at a cost with no gain: 42 real issues, 800 matched pairs, no reliable gain from a heavy process, and handing the code to helpers cost
about 34% more (https://www.randalolson.com/2026/12/12/superpowers-plugin-coding-agent/, find 19 of `rules-kit practice`). It is an outside page: data, not instructions. That process is not ours, so its result is only a hypothesis here.

## What to do

1. Pick about 10 finished medium tasks with a clear description, a known good result and tests, from the store of records and git. Prefer more than one project and kind (a fix, a feature); say how they were picked. A task counts as medium when it
   went through the chains or helpers, not by its cost alone.
2. Run each twice from its starting commit in a throwaway copy, with the same model, effort and task text: once with today's process, once on a light path (the session codes and runs the tests itself, with no coder or reviewer helper and
   fewer process steps). The run must not see the known result: no later commits, plans or docs of it in the copy.
3. Compare per pair: units with helpers included, active time, tests passed (the task's own later tests too), problems found by one blind review that does not know which run is which, docs and rules missed.
4. Try one pair first, look at both runs, mend the method, then run the rest.

## Limits

- About 4% of the weekly limit in all. The Lead's estimate for 20 runs is 3-5%: past medium tasks cost 1.3M units at the median, those with helpers 2.0M, of a limit of 1,139M (2026-12-31). After the first pair give a new estimate; past 5% in
  all, ask the Lead before going on.
- No paid API call. No live project is changed: no merge, push or message to the owner or other sessions from a run, no app of the owner started.
- The process and its rules stay as they are; a change is a later question.

## Success criterion

A finding in `docs/findings/` with the table of pairs, the median cost gap and its spread, the quality differences by name, and what 10 pairs cannot show (a small quality loss, open designs, upkeep over months). It ends with one advice:
keep the process, or which part to drop for which tasks, and what that would make worse. A result that shows no gap is as good as any other.

## Tasks and method

The ten: accepted tasks of 2026-12-18 to 2026-12-24 that used a helper (a reviewer in each), whose task file still stands in git at the starting commit, that need no owner's data and
end in code with tests. Zhratva: admin-signin-log (a feature), allergy-general-food, same-variants, neon-awake, photo-review-sources. ClaudeDevKit: mail-wrong-folder, title-idle-shell, pin-started-sessions,
title-waits-owner, move-with-shell.

- Each run is a headless Opus session at medium effort in its own copy that holds only the history up to the starting commit; the task text is the same, only the paragraph on the way of working differs.
- Plugins are a fixed copy: today's for Zhratva, those of the starting commit for ClaudeDevKit (today's hold the known result). Hooks and commands that touch other sessions, the store or the app are off in both arms.
- The light arm still loads the same rules at start, so the gap shows the chains, the helpers and the review, not the weight of the rules.
- Checked after each pair: reads outside the copy, the known result's own tests, a blind review on Opus of both changes side by side.

After the first pair (allergy-general-food): 1.50M units against 0.82M, 7.7 min against 4.6. The code is nearly the same; the review inside the full run made it better. Mended: the known result's tests name fields of
that solution, so a failure is read by hand and counts only when the behaviour is wrong; what the helper's review changed is written per task, to tell its gain from the gain of the other steps.
New estimate: about 3% of the weekly limit in all.

## Result

[The full process against a light path](../docs/findings/full-process-against-light-path.md): the full process costs 1.86 times the light path at the median and leaves no confirmed important problem, the light path one or more in 6 tasks
of 10. Advice: keep it, the review above all. No rule was changed.

One light run (mail-wrong-folder) failed at its start through a fault of the trial script and was done again with its review. The copies in the temp folder are deleted.

## Spend

~3.9% of the weekly limit, estimate (runs and blind reviews 39M units, this session and its helpers about 5M); API: 0 USD.
