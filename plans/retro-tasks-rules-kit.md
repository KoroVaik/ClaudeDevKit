# Retro tasks: rules-kit, spend-kit, pc-kit

Status: started 2026-12-18 by the Lead from the task lines and the unbuilt lines of the retro (Retro: ClaudeDevKit, 2026-12-18); no owner ask.

For each line: first check whether it is already built (the code, the plugin's releases.json, `rules-kit list`); if it is, only tie the item to the commit that built it, else build it with a test. Each line ends with its item key: pass it to `rules-kit change --item <key> --set <set>` and add the trailer line `Retro-Item: <set>/<key>` to each commit that builds it. An item that should not be built gets its reason here and in the final report.

New:
- fixes.py gives no figure score to an item with no linked problems (rules-kit/check-figure-all-sessions); BACKLOG defect, remove it there
Not built earlier (7+ days):
- rules-kit parts has no project filter (rules-kit/parts-no-project-filter)
- retro due counts all projects (rules-kit/retro-due-counts-all-projects)
- the scan takes an empty mail text (rules-kit/scan-empty-mail-text)
- the scan plan advance repeats (rules-kit/scan-plan-advance-repeat)
- a talk packet with no JSON (rules-kit/talk-packet-no-json)
- the talk yes/no false hits (rules-kit/talk-yes-no-false-hits)
- retro.py skips duplicate tool_use and tool_result rows by id (ClaudeDevKit/retro-counts-duplicate-tool-rows)
- the scan sums subagent runs (ClaudeDevKit/scan-sums-subagent-runs)
- spend-kit signals.py same_task flags a numbered round as redone (spend-kit/numbered-round-flagged-redone)
- a move ask after the cache is cold, cause unknown (pc-kit/move-ask-after-cache)

Success criterion: every line above is built, tied to its commit, or has a reason not to; tests and lint green; each touched plugin bumped once with its release mark.

## Result (2026-12-18)

Built now, rules-kit 0.1.47:
- check-figure-all-sessions: an item with no linked problems gets only `returns: no linked problems`, no `figure:` line.
- scan-empty-mail-text (first built in 45cfa5f, letters still read as empty on 2026-12-15 and 17): the text also comes from
  a `printf`/`echo` in the command or a file an earlier call wrote; else the kind word and a note, never «(empty)». On the
  real transcripts of the last 6 days: 113 letters, 0 empty, 3 with the note.
- talk-yes-no-false-hits (parts built in 45cfa5f, 4930edf, de7d5a3): «чого» and other missing word forms, a short question
  with «що»/«як» inside, and a status line («Працює:») no longer give a hit.

Already built, checked in the code and tied to the commit with `rules-kit change`:
- parts-no-project-filter, retro-due-counts-all-projects, talk-packet-no-json: 8773430.
- scan-plan-advance-repeat: 45cfa5f. retro-counts-duplicate-tool-rows: d2cf481. scan-sums-subagent-runs: b52b9a0.
- numbered-round-flagged-redone: e7f9444 (daily runs and shared docs: de7d5a3).
- move-ask-after-cache: 6de097b found the cause (the file's write time moved with no new turn). The watcher log since then:
  every ask at 50-51 min idle but one, a scheduled session at 99 min on 2026-12-16, cause not checked.

spend-kit and pc-kit needed no change, so no bump. Each new test fails on the old code.

Spend: ~0.3% of the weekly limit, estimate; API: 0 USD
