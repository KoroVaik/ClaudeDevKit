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
