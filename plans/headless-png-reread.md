# Headless ui-tester re-reads its own PNG shots

Status: building in «M: Перечитування знімків у перевірках браузера» (started 2026-12-05).

Source: «Retro: ClaudeDevKit» done report, 2026-12-05 14:28, critical item: «headless ui-tester у Zhratva (96f48c2c)
перечитує свої PNG, потрібне переформулювання browser-checks.md:59». The retro's own fix of that line («рядок про PNG у
headless») was rejected by its approver and reverted, so the item came to the Lead.

Place: plugins/web-kit/browser-checks.md:58-61 (the screenshots bullet of the headless brief).
Task: find in the Zhratva session 96f48c2c (its transcript under C:/Users/korov/.claude/projects/) why the tester
re-reads its PNG files (cost, what it did), and why the approver rejected the retro's fix (rules-kit list / the retro's
records); reword the rule so the tester does not re-read its own shots, through rules-kit:edit-rules (a retro critical
item: the Lead starts it with no owner ask). Bump web-kit with its release mark.
Success: the reworded rule covers the 96f48c2c case on a replay (rules-kit replay) and breaks no good part.
