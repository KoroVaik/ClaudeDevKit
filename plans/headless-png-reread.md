# Headless ui-tester re-reads its own PNG shots

Status: done 2026-12-05, web-kit 0.4.14.

Source: «Retro: ClaudeDevKit» done report, 2026-12-05 14:28, critical item: «headless ui-tester у Zhratva (96f48c2c)
перечитує свої PNG, потрібне переформулювання browser-checks.md:59». The retro's own fix of that line («рядок про PNG у
headless») was rejected by its approver and reverted, so the item came to the Lead.

Place: plugins/web-kit/browser-checks.md:58-61 (the screenshots bullet of the headless brief).
Task: find in the Zhratva session 96f48c2c (its transcript under C:/Users/korov/.claude/projects/) why the tester
re-reads its PNG files (cost, what it did), and why the approver rejected the retro's fix (rules-kit list / the retro's
records); reword the rule so the tester does not re-read its own shots, through rules-kit:edit-rules (a retro critical
item: the Lead starts it with no owner ask). Bump web-kit with its release mark.
Success: the reworded rule covers the 96f48c2c case on a replay (rules-kit replay) and breaks no good part.

## Result

- Cause (transcript read): the Manager's brief told the headless ui-tester to save every shot into a named folder with
  its own names; the tester passed `filename` on 73 of 79 shots, a named shot returns no inline image, so it Read 57 PNGs
  back (3 true re-reads). The retro's fix was rejected for clashing with line 59 and agents that Read web-kit-shot PNGs.
- Fix: browser-checks.md "Two browsers": the caller names no shot folder or file names in a headless brief; the tester
  never passes `filename`, even if asked, and never Reads its shot PNG back (a new shot to look again). claude-facts
  entry on the headless browser reconciled (a named shot: no image, lands in the output folder, not the session's).
- Replay: problem part 96f48c2c covers; good part a3b834bb ok. rule-reviewer: none.
- Spend: ~0.2% of the weekly limit, estimate; API: 0 USD
