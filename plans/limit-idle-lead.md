# A limit notice does not wake an idle Lead

Handed by the retro, 2026-12-18 (item pc-kit/limit-notice-wakes-idle-leads, file
`~/.claude/rules-kit/sets/pc-kit/items/limit-notice-wakes-idle-leads.md`).

Owner's «Так.», 2026-12-18, to: «Не будити Lead повідомленням про ліміт, коли він спить і нічого не працює? (прочитає
його, коли прокинеться)».

## What changes

- A live Lead that is idle and has no working task session gets no `ЛІМІТ:` line and no reset line as a wake of its own.
- The notice is held, and the Lead gets only the latest one (the newest threshold, or nothing when the limit has reset
  meanwhile) together with whatever wakes it next, or as soon as one of its sessions works again.
- A Lead that works, or has a working task session, gets the lines at once as now: long work must still wind down.
- A Lead whose work was held by a weekly notice of 95% or more still gets its reset line at once, or the held work would
  never go on.

Places: `plugins/pc-kit/scripts/watch-servers.ps1` (limit notices, around line 1905), its README, the feature
`docs/features/wind-down-at-weekly-limit.md` («Thresholds»), and `limits.md` of the project-lead skill where it says when
the lines come. The owner messages a Lead directly: how such a Lead learns of a held notice before it starts long work is
part of the task (the watcher, or a check the Lead already runs).

## Success criterion

The watcher's tests show: an idle Lead with no working session gets nothing at a threshold and one line at its next wake;
a Lead with a working session gets it at once; a Lead with held work gets the reset line. Old tests pass.
