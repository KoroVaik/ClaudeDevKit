# Backlog checks an agent can close without the owner

A read-only look of 2026-12-23 by «Discuss: Увесь беклог» sorted the live checks of `BACKLOG.md`. This task takes those that need
neither the owner nor an event. The look is a hint, not a decision: check its evidence (transcript ids, times UTC) before you act on it.

## Close, after a check of the evidence

### Zhratva lists its whole-store court commands in its profile's `## long...

Zhratva lists its whole-store court commands in its profile's `## long commands`; needs the owner's yes to a migration entry or a Zhratva task.
  [Run long commands in the background](../docs/features/run-long-commands-in-the-background.md)

Look: Settled, may be closed: Zhratva's profile has the list since 2026-11-23, commit `21fefe58`, 4 refusals.

### Run a 20-call batch of the catalogue judge in Zhratva with the hook on...

Run a 20-call batch of the catalogue judge in Zhratva with the hook on and count the failed shell calls, the live half of the check that the refusals cut the failures; needs a Zhratva run.
  [Stop the known Windows shell traps](../docs/features/stop-the-known-windows-shell-traps.md)

Look: Settled: judge batches of 63, 13 and 14 shell calls with 0 failed (`6e0c473f`, `22f5036a`).

### Check the mailbox live: a ГОТОВО sent while the owner talks with the L...

Check the mailbox live: a ГОТОВО sent while the owner talks with the Lead gives only the one line «**Злито:**» in the
  Lead's chat while the talk is still on (the merge within about a minute is seen: 10-13 s, three cases). Watch three open doubts: the talk window follows only the first reply after the owner's last
  message (a later reply on an event opens none); when `mail send` fails on an unreadable session list, the hook still
  refuses a SendMessage of ГОТОВО, ЧЕКАЮ or ПРОДОВЖУЮ; one watcher test run once failed on two mail tests, cause unknown.
  [Session mailbox](../docs/features/session-mailbox.md)

Look: Main part settled: one «**Злито:**» line in a live talk (`867ed2f4`, 2026-12-23 17:54); its three doubts gave no new sign: keep only a doubt that is worth an item.

### Check live in the next «Discuss:» session (dev-kit 0.1.299 or later) w...

Check live in the next «Discuss:» session (dev-kit 0.1.299 or later) whose closing check finds an open point on the
  rules or the owner's own work: the owner is asked about it. [Hand work to the project lead](../docs/features/hand-work-to-the-project-lead.md)

Look: Settled (`383025ce`, 2026-12-18 22:03).

### Check live (dev-kit 0.1.303): a talk session that showed a result and...

Check live (dev-kit 0.1.303): a talk session that showed a result and asks nothing has «(1)» in its title; one that
  waits for another session has «(Z)» and sends no reminder ([plans/discuss-verdict-mark.md](discuss-verdict-mark.md)).
  [Session titles show state](../docs/features/session-titles-show-state.md)

Look: Settled: one case of each mark; the `(Z)` wait lasted only 2 min.

## Fix

### Check in Zhratva, on a few helper waits in sessions started with dev-k...

Check in Zhratva, on a few helper waits in sessions started with dev-kit 0.1.295 or later, that the stated time is
  within about 2 times of the real one ([plans/wait-estimates.md](wait-estimates.md), point 5). On 2026-12-18 shell
  waits were, helper waits were said 2-16 times too long: they got no hint (fixed in 0.1.295).

Look: Broken: of 34 helper waits over a minute 10 were within 2 times of the real time, 23 were said too long.

### Check live that «Беру айтем» comes before the fix in a «Design:» sessi...

Check live that «Беру айтем» comes before the fix in a «Design:» session started after dev-kit 0.1.296, and that the
  reminder brings no extra message while an item is tuned. [Design a screen](../docs/features/design-a-screen.md)

Look: Broken in part: «Беру айтем» comes before the fix, 5 of 5, but the reminder still fires 3-7 s after it.

## Check and close, or file what is broken

### Check live that a background session whose process died shows `(!?)` a...

Check live that a background session whose process died shows `(!?)` after 10 minutes, and its earlier mark again
  after it comes back. [Session titles show state](../docs/features/session-titles-show-state.md)

Look: To finish with a throwaway session.

### Watch the first real runs of `rules-kit pick` and `sweep`: do the coun...

Watch the first real runs of `rules-kit pick` and `sweep`: do the counts pick the right sessions
  (`sweep` ran on 2026-12-16, 17 and 18; `pick` was skipped each time).
  [Fix agent problems in the retro](../docs/features/fix-agent-problems-in-the-retro.md)

Look: To finish: compare the picks with the owner's corrections.

### The retro watches the silent Lead event turns for misses and false cat...

The retro watches the silent Lead event turns for misses and false catches until 2026-12-27.
  [One look for service lines](../docs/features/one-look-for-service-lines.md)

Look: To finish: read the 39 refusals.

### Check live in the next «Design:» session (dev-kit 0.1.297 or later): a...

Check live in the next «Design:» session (dev-kit 0.1.297 or later): after a second place gets a slider, `hidden` in
  the state file holds the first place's keys, the popup no longer shows them and their values still work.
  [Design a screen](../docs/features/design-a-screen.md)

Look: To finish: one popup screenshot; only if a test copy can show it without the owner's sandbox session «Design: Зауваження з телефона», which runs now.

## Notes from the Lead

- Closing an item removes it from `BACKLOG.md`; a result worth keeping goes to its feature. A broken thing that is small is fixed here, a larger one is filed in `BACKLOG.md`.
- The talk «Discuss: Увесь беклог» (branch `c/discuss-backlog`, paused, waits on the owner) edits `IDEAS.md`, `PROGRESS.md` and `plans/discuss-backlog.md`: leave those three alone.
- You may delete `plans/compact-by-session-kind.md` (its work is in main and the text for Job is sent to L: Job on 2026-12-24) after moving anything lasting to its feature and fixing the links to it, except those in the three files above.
- No message to a session of another project, and nothing in a running session of the owner.

Success criterion: each of the 11 items is gone from `BACKLOG.md` with its evidence named here, or stays with one line on what it still waits for; for a fix, a test that failed before it.

## Status

- In work since 2026-12-24. Spend: ~0.8% of the weekly limit, estimate; API: 0 USD
- Released in the branch: agent-kit 0.2.49, dev-kit 0.1.329, rules-kit 0.1.66.

### Result by item (times UTC)

1. Zhratva's long commands: closed. The profile has the list since commit `21fefe58` (2026-11-23); real refusals by it: 2 seen (2026-11-24 20:09, 2026-11-26 22:28),
   not 4 as the look said.
2. The judge's shell calls: closed. `6e0c473f` helpers of 63, 52, 48, 47, 43 calls with 0 failed; `22f5036a` 61, 13 and 14 with 0. Not every batch is clean
   (`6e0c473f`: 52 calls with 2 failed, 32 and 26 with 1).
3. Mailbox in a live talk: closed. `867ed2f4`, 2026-12-23 17:54:50: the answer and one line «**Злито:**». The three doubts are dropped: none was seen
   again, and a failed `mail send` is retried by the rule (`dev-kit:manager`).
4. Closing check asks the owner about an open point: closed. `383025ce`, 2026-12-18 22:02-22:04: the reviewer's gap became a question, he answered «Добре.».
5. `(1)` and `(Z)` of a talk: closed. `af5245b7` stands with an implied `(1)` now; `e77043d1` waited for a Manager 2026-12-24 02:08-02:14 after a `ЧЕКАЮ`.
   That such a wait sends no reminder was not seen live (every wait was shorter than the first reminder).
6. Time told for helper waits: fixed, the item stays for new runs. Figures and cause: [wait-estimates](wait-estimates.md), «Check of 2026-12-24».
7. «Беру айтем»: fixed and closed. The false reminders right after the shot (`2f61922a` twice, `c3b15882` three times) all had the shot and the edit in one message, which
   the host writes to the transcript only when it ended. The hook now notes the shot itself. While tuning the reminder still comes as a quiet
   note to the session; no extra message to the owner came from it.
8. `(!?)`: not seen live, the item stays. A throwaway session killed at work got the state `crashed` and Claude itself restarted it within about 8 s, three times
   out of three. A second try (stopped with `claude stop`, its state then set to `crashed` by hand) showed no mark in 15 minutes, but proves nothing: the stop
   archived it in the app, and the check leaves archived sessions alone on purpose. To try again: kill an idle throwaway session's process (no
   `claude stop`), set its state to `crashed`, wait 11 minutes. The 10-minute rule itself is covered by `test_crash_shows_after_ten_minutes_with_no_process`.
9. `rules-kit pick` and `sweep`: closed, two defects fixed. `pick` did run (8 runs with packets since 2026-12-16). In ClaudeDevKit it took other projects' sessions
   (all 6 talk picks of 2026-12-18), and `deep-cost` counted 0 findings, so the retro made it rarer. It now
   ties an item to a finding by the session and any shared line: 6 findings for ClaudeDevKit, 1 for Zhratva, 8 for Job (sets both review count in each).
   On the Lead's word (2026-12-24) `pick` is set back to every retro in ClaudeDevKit and Zhratva; Job stays at every 3rd.
   `sweep` ran in each retro of 2026-12-16 to 24; its list was not compared with git.
10. Silent Lead turns: closed. 68 refusals since 2026-12-13: 44 right, 21 false, 3 unsure; 7 misses. No loops. False ones fixed: the «Відкрий» line with a link (9),
    the no-change line after the restart line (2), «Пуш» (1), «Від «...»» (1); 7 were fixed on 2026-12-14; 1 stays on purpose (a title one minute ahead
    of its message, an older test asks for the refusal). Misses: the hook now takes the last message from the call; that lag as their cause is assumed.
11. Hidden controls of settled places: closed. `51aa23c0`, 2026-12-18 21:10-21:15: `hidden` held the first places' keys, their values stayed. An isolated copy of Zhratva's
    popup (headless, no sandbox session touched): a hidden «Відступ» is not in the popup and its value 61 still sets the height; without `hidden` it shows.

`plans/compact-by-session-kind.md` is deleted; its lasting part was already in `docs/features/catch-wasted-work.md`. `PROGRESS.md` still links to it (the Lead's file).
