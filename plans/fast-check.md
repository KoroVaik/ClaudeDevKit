# The retro's check of its fixes runs in about a minute

Task «M: Швидка перевірка ретро», 2026-12-18. A defect the Lead measured today.

## Now

`rules-kit check --project C:/Users/korov/MyRepositories/ClaudeDevKit` ran over 10 minutes and was stopped unfinished:
170 items listed, about 147 s of processor time of 640 s, so most of it waits (a guess: one or more `git` processes per
item; not checked). Measured on the code before rules-kit 0.1.50; the version after it did not finish in 6 minutes
either. The retro runs this command, so each run pays the wait.

## Wanted

Find where the time goes first (a profile on the real data), then remove the repeated work (for example one read of the
reflog per repository, one read of each transcript). The output stays the same.

## Success criterion

On the real data the command finishes in about a minute, and its lines are the same as the old code's for the same items
(compare on a subset where the full old run is too slow; the data may gain new sessions between runs). The tests pass.

## Not in scope

What the check counts or prints; other commands of the retro, unless they share the slow function.

## Result (2026-12-18, rules-kit 0.1.51)

- Cause: for each item `fixes.reached` ran one `git merge-base` per reflog entry of main (981 entries): about 85-90% of
  the old time. The rest was reading the same transcripts again for each item.
- Change: `fixes.Reads`, one per command, holds each repository's reflog and commit graph, the transcript list and a few
  facts per transcript. `due` uses it too (it shares the slow functions).
- Measured on the real data: all 207 items in 23 s (the old code: about 14 minutes of run time summed over 8 parallel parts).
- Same output: all items in 8 parts, old against new. The fix moments matched on live data for every item the old code
  reached (one was cut by the time limit). The sessions and figures matched on one frozen list of transcripts, apart
  from 2 lines whose counts come from the live store, which grew between the runs.
- Spend: ~0.1% of the weekly limit, estimate; API: 0 USD.
