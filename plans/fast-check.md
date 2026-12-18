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
