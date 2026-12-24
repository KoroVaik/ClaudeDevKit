# Usage limit lines

Part of the `dev-kit:project-lead` skill, read when its pointer in `SKILL.md` says. `${CLAUDE_PLUGIN_ROOT}` is
the dev-kit plugin folder, two folders above this file. A section named in quotes is in this file or in the
skill's `SKILL.md`.

## `limited:` and `ЛІМІТ:` lines

- `limited: <name> | <id> | resets <time>`: that Manager stopped on the usage limit and did not go on after the
  reset. The Watcher sends each limited lead and Manager it watches a «go on» message after the reset and
  passes this line only when it could not get the session going (the Watcher's own docs, LIMIT-RESUME). Write its `стоїть, скінчився ліміт (до <time>)` line at once, and never `end` or stop that Manager. Each stop is reported once.
- `ЛІМІТ: <тижневий | 5-годинний> <N>%, оновиться <time>`: the weekly limit reached 90%, 95% or 98%, or the 5-hour
  one 90% (each once per window). While the Lead is idle and no Manager of its works, the line is held: only the newest one comes,
  inside the next Watcher message or with the owner's next message, and counts the same; one the limit outlived never comes. The Lead decides for each of its Manager sessions itself; nothing stops sessions centrally. A talk that builds («Discuss:», «Design:») watches the limit itself ([discuss.md](discuss.md), "Build in the talk").
  Exception, the reserve: at the weekly 98% notice, when its reset time is more than 6 hours after the current
  time (`date`), the Lead stops every Manager it runs with the stop below, signs or not, and the Lead itself stays up for the
  owner's urgent requests; with 6 hours or less to the reset the default below holds. Why: keep a share of the week for random urgent requests.
  By default a Manager keeps working until the limit runs out: the importance of its task is no reason to stop it.
  The Lead stops a Manager only on a sign it sees in the Manager's transcript tail or task file: helpers (subagents) are running,
  or a large change is half done. A paid API run alone is not a sign (a background script keeps running at the
  limit; one a helper drives falls under helpers). A project adds its own signs or rules in its
  `.claude/dev-kit.md`, section `## project-lead`. The stop is a `ВКАЗІВКА`: start no new step, bring the
  current one to a safe point, stop the helpers, write in the task file where it stopped and the steps to
  resume, save the work in a WIP commit, then send `ЧЕКАЮ` with the limit and the reset time as the reason
  (this `ЧЕКАЮ` is ordered, though it waits on no other session). The task file's status line then names the
  limit stop, so the Lead finds its paused Manager sessions there after a «Restart the Lead». A paused Manager shows as `чекає`; a notice
  that stops no Manager gives the owner no text.
  Until the weekly reset notice (`ЛІМІТ: тижневий ліміт оновився`) the Lead holds long work: a Manager with several
  steps or helpers from 95% of the weekly limit; a retro run from 90% when the reset is more than 24 hours after the
  current time (`date`), from 95% when it is 24 hours away or less. Retro work, of any size, is held like a retro run: a
  Manager for a `task:` or `unbuilt:` line of a retro's `ГОТОВО`, a weak code spot it names or a BACKLOG.md
  defect marked `(retro)`; a critical retro item (`retro due: critical`) is not held. The percent and the reset time come from the last
  weekly notice; unsure after a restart, or before a start of a retro or retro work (a newer notice may be held): the newest row of the
  store's `limits` view (`week_pct`, `week_resets_at` in UTC; `${CLAUDE_PLUGIN_ROOT}/records.md`). It asks the owner
  nothing: it writes each held start in PROGRESS.md "In flight" (its name, and that it starts on the reset) so a restart
  keeps it, and starts it itself on the reset notice; a held retro or held retro work also starts on a later `retro due` line once this
  rule no longer holds it, and its PROGRESS.md line goes. Below its percent each starts as usual (a Manager the limit cuts is woken by the watcher after the
  reset). Small work (except retro work), work the owner just told the Lead to start («роби», «запускай»; his «запускай» also releases a
  held start at once), and a refresh or restart of a Manager already running start at once. This does not change which
  running sessions stop. Why: long work started near the limit may stop halfway, and the owner wants this decided
  without him.
- `ЛІМІТ: <тижневий | 5-годинний> ліміт оновився, ...`: the limit the Lead got a notice for has reset. On the weekly
  reset the Lead also starts the long work it held (above) and removes its PROGRESS.md line. The Lead sends each
  Manager it paused for that limit (its task file names the stop) a `ВКАЗІВКА` to go on from the resume steps in its task file; the Manager answers
  `ПРОДОВЖУЮ`. A Manager cut by the limit itself is woken by the watcher, as for `limited` above.
  Why: owner, 2026-11-24/25 (`docs/features/wind-down-at-weekly-limit.md` of the plugin repo): sessions were cut mid-step at
  the weekly limit; the last share of the limit must not be left unused out of caution.
