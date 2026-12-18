# A waiting timer is not work: (Z), not (>)

Task of the Lead, 2026-12-19, from the owner's words in the Lead's chat with a screenshot of the phone's session list
(«(>) L: Job»): «Lead job чомусь має статус, що він чогось з чимось працює, замість того, щоб чекати. Тобто кутова дужка
замість Z. Хоча там ніякої роботи не виконується взагалі, я зайшов, глянув.»

Feature: [Session titles show state](../docs/features/session-titles-show-state.md): «(Z)» means it waits for its next run.

## Cause (read by the Lead, 2026-12-19 00:45)

- `L: Job` stands idle (process status `idle`) with an hourly `CronCreate` timer. Its `~/.claude/jobs/8ce8d599/state.json`
  holds `"inFlight": {"tasks": 1, "kinds": ["session_cron"]}`.
- `_tasks` in `plugins/dev-kit/scripts/title_count.py` takes `tasks` as running helpers and commands and does not look at
  `kinds`, so both the Stop hook and `is_working` set `>`.
- Kinds seen on this PC: `session_cron`, `local_agent`, `local_bash`.

## What to do

- A scheduled timer alone never counts as work; a timer next to a running helper or command still shows `>`. Check what the
  number and the list hold when both are there, and whether a monitor needs the same (the Stop hook already leaves it out).
- «(>) L: Zhratva» stood in the same screenshot: at 00:45 its job file had no tasks in flight. Find whether that mark was
  right at the time or has another cause; a second small cause in the same script is fixed here too.
- Say the rule in the feature file with this example; add the fact to `plugins/dev-kit/claude-facts.md` through
  `dev-kit:facts-keeper`.

## Success criterion

A test with the job state above gives `Z` and fails on the old code; a running helper, with or without a timer, gives `>`;
the tests of the titles pass; after the merge the title of `L: Job` turns to «(Z)» by itself at the next regular check.
