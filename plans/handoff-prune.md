# Retro task: safe pruning of handoff files

Status: started 2026-12-10 by L: ClaudeDevKit from the ГОТОВО of Retro: ClaudeDevKit (2026-12-10).

Give the global skill continue-work-in-another-context (C:/Users/korov/.claude/skills/continue-work-in-another-context/SKILL.md:88, «Keep the newest 10 files ... delete older ones») a ready safe command or script that keeps the newest 10 handoff files; its wording leads to a refused rm.

The script may live in this repo (a plugin bin command) or beside the skill. The skill text is the owner's global file: send the Lead the exact wording change as a ПИТАННЯ before editing it.

Success criterion: the command keeps the newest 10 files in a test folder, is not refused by the hooks, and the skill names it.
