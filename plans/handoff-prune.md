# Retro task: safe pruning of handoff files

Status: started 2026-12-10 by L: ClaudeDevKit from the ГОТОВО of Retro: ClaudeDevKit (2026-12-10).

Give the global skill continue-work-in-another-context (C:/Users/korov/.claude/skills/continue-work-in-another-context/SKILL.md:88, «Keep the newest 10 files ... delete older ones») a ready safe command or script that keeps the newest 10 handoff files; its wording leads to a refused rm.

The script may live in this repo (a plugin bin command) or beside the skill. The skill text is the owner's global file: send the Lead the exact wording change as a ПИТАННЯ before editing it.

Success criterion: the command keeps the newest 10 files in a test folder, is not refused by the hooks, and the skill names it.

## Work

- Script drafted: `prune_handoffs.py` (Python, os.remove, keeps the newest N `<YYYY-MM-DD-HHmm>-*.md` by name). Tested on a folder of 13 files plus one other file: kept the newest 10, deleted 3, left the other file; the Bash hooks did not refuse it.
- Placement: beside the skill (`C:/Users/korov/.claude/skills/continue-work-in-another-context/prune_handoffs.py`), since the global skill runs in projects without dev-kit, where a plugin bin is not on PATH.
- Proposed skill line 88: «Keep the newest 10 files in the project's handoff folder: run `python -I -X utf8 C:/Users/korov/.claude/skills/continue-work-in-another-context/prune_handoffs.py C:/Users/korov/.claude/handoffs/<project>` (never `rm`: a guard refuses it).»
- Waiting for the Lead's yes (ПИТАННЯ) before writing to the global skill folder.

Spend: ~1% of the weekly limit, estimate; API: 0 USD
- Done after the Lead's yes: script placed beside the skill, line 88 changed as proposed. Not committed: the local `.claude` git ignores `skills/` (`.gitignore` line 1 `*`, no exception for skills), so the skill folder is untracked there.
