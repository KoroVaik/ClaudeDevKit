# The full process against a light path

Measured 2026-12-31. The question: do the skills' steps, the helpers and the review earn their cost on medium tasks.

## How it was measured

Ten finished tasks of 2026-12-18 to 2026-12-24 were done again twice from their starting commit, each in its own copy that held no later history: once by today's process, once on a light path (the session codes and tests
itself; no skills, no helpers, no review). Same model (Opus 5.6, medium), same task file. All ten had used a review helper in real life, have tests, and need no owner's data; one is a feature, nine are fixes.

- Both arms load the same rules at start, so the weight of the rules is not measured. Hooks and commands that touch live sessions were off in both.
- Plugins: today's for Zhratva, those of the starting commit for ClaudeDevKit, since today's hold the known result. One full run (title-idle-shell) also got two start hooks the others did not.
- One blind reviewer per pair (Opus) saw both changes and the known result, not how they were made. A second helper then tried to disprove each important problem; a third read what the full runs' reviews changed.
- The tool calls were searched for reads of the main checkouts: none.

## Result

Units in millions, helpers included. "Real" is an important problem that the second check confirmed.

| Task | Units, full / light | Ratio | Minutes, full / light | Important problems, full / light | Of them real, full / light | Blind choice |
|---|---|---|---|---|---|---|
| admin-signin-log (feature) | 1.92 / 1.02 | 1.88 | 10 / 10 | 0 / 0 | 0 / 0 | light |
| allergy-general-food | 1.50 / 0.82 | 1.82 | 8 / 5 | 0 / 1 | 0 / 1 | full |
| same-variants | 3.31 / 1.43 | 2.31 | 18 / 13 | 0 / 2 | 0 / 1 | full |
| neon-awake | 2.35 / 1.09 | 2.16 | 13 / 16 | 0 / 1 | 0 / 1 | full |
| photo-review-sources | 2.67 / 1.55 | 1.73 | 26 / 20 | 1 / 1 | 0 / 0 | light |
| mail-wrong-folder | 2.11 / 1.47 | 1.44 | 33 / 20 | 0 / 1 | 0 / 0 | full |
| title-idle-shell | 2.75 / 1.48 | 1.85 | 40 / 25 | 0 / 3 | 0 / 3 | full |
| pin-started-sessions | 1.75 / 0.81 | 2.16 | 22 / 22 | 0 / 0 | 0 / 0 | full |
| title-waits-owner | 1.12 / 0.60 | 1.86 | 14 / 14 | 0 / 1 | 0 / 1 | full |
| move-with-shell | 3.39 / 1.93 | 1.76 | 21 / 19 | 1 / 4 | 0 / 3 | full |
| Median, or sum | 2.23 / 1.26 | 1.86 | 20 / 17 | 2 / 14 | 0 / 10 | 8 / 2 |

- Claim: the full process costs 1.86 times the light path at the median (middle half 1.75-2.16, all 1.44-2.31), about 1.0M units or 0.09% of a weekly limit more per task. The time gap is small and noisy, as other runs shared the PC.
- Claim: the light path left a real important problem in 6 tasks of 10, the full process in none. The blind reviewer called the success criterion met in 9 full runs and 4 light ones, partly met in the rest.
- Claim: the known results' own tests hardly tell the arms apart. Most of their failures are the same in both and many come from names or data shapes of that solution. One case separates them: a cut server command with work after it, wrong only in the light
  title-idle-shell. One small miss is common to both (a wait for «the "Done" button» in title-waits-owner). Not every shared failure in the ClaudeDevKit tasks was traced to its cause.

What the light path left wrong (real, by name):

- allergy-general-food: a side effect on the «Не люблю» screen, a product loses its button, with no word of it.
- same-variants: two different products of one general food («куряча грудка», «куряче стегно») become one with no notice.
- neon-awake: after a long outage the worker may start working up to an hour late, and nothing can wake it.
- title-idle-shell: the reminder pushes and the report clock still take a server for work; the Watcher's part never fires on real data; real jobs lose the work mark.
- title-waits-owner: a script's wait for a page element is taken for a wait for the owner.
- move-with-shell: the move falls back in the very case of the task; the sessions are told that commands ended when they may run; a Lead's turn can still be cut.

Docs and rules missed: small slips in both arms (a stale sentence, a missing file in a list), somewhat more on the light path. None changed the choice.

## Where the cost and the gain come from

- Claim: up to the review a full run costs about as much as a whole light run (0.93 of it at the median). The review and fact helpers took 4.3M of the 22.9M units of all full runs, the work after the launch of the first review 7.1M (it also holds
  the last tests, docs and the commit). So reading the skills is not the visible extra; the review and the work it causes are.
- Claim: of the 10 real problems the full run had 4 as well until its review named them; 6 it never had. The review also led to about 17 other fixes of wrong behaviour in 7 of the 10 tasks, three of them critical by one helper's
  estimate (a different product merged away, twice; a work mark lost while tests run).
- In admin-signin-log and pin-started-sessions the review changed only docs, test marks and wording. Nothing in the task files told these two from the rest beforehand.
- Why 6 problems never arose in the full runs is not known: the skills' steps or chance. One run per arm cannot tell.
- No full run used `dev-kit:coder`: the sessions coded themselves. So the outside claim that handing code to helpers costs about 34% more was neither tested nor touched.

## What ten pairs cannot show

- A small quality gap, or a gap of one kind of task: nine of ten are fixes, in two projects.
- Chance between two runs of the same arm: each ran once.
- Open designs, tasks with screens, talks with the owner, and upkeep over months.
- A judge of another kind: the blind reviewer, the runs and their review helpers are all Opus, so they may look for the same faults and miss the same ones. The blind reviewer also saw the known result.

## Advice

Keep the process as it is for medium tasks, the review above all.

- Dropping all of it would save about 1.0M units a task: at the pace of 2026-12-17 to 2026-12-30 (131 task sessions with a reviewer or coder) about 6% of a weekly limit a week. It would make worse what the limit is saved for: 6 tasks of 10 would land with a
  real important problem, and each repair is a task of its own (0.6-1.9M units even on the light path), besides what the owner meets first.
- Dropping only the skills' steps promises little: the full runs were no dearer than light ones before the review.
- Dropping only the review would save most of the gap and lose the fixes above.
- Small tasks already skip all this («Size check first» in the `dev-kit:manager` skill); nothing here speaks against it.
- Not measured, the one open way to save: a light path that keeps one review.
