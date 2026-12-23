# Scripts that are fixed again and again

Status: open. Source: the retro of 2026-12-23 (item ClaudeDevKit/weak-code-scripts): each of these files had 3-7 fixes in 30
days. No owner ask is needed (the retro slot's skill, "The Lead's part").

- rules-kit: `scripts/retro.py`, `scripts/fixes.py`
- dev-kit: `scripts/sessions.py`, `scripts/self_push.py`, `scripts/unchanged_line.py`
- agent-kit: `values.json`

Goal: fewer repeated fixes in these places, not smaller files for their own sake.

## Steps

1. Read the fix commits of the last 30 days of each file (fixes only, not features) and group them by the cause they
   share: the same state read in two ways, one rule kept in two places, a format parsed in several spots, a missing test.
   Count how many past fixes each cause explains.
2. Pick only the causes that explain 2 or more past fixes, and for each the smallest change of structure that would have
   prevented them. A file with no shared cause stays as it is; say so.
3. Build the picked changes one commit each, with no change of behaviour, the existing tests green, and a test that would
   have caught one of the past fixes. Each such commit has the trailer `Retro-Item: ClaudeDevKit/weak-code-scripts`.

A plan of more than about 3 such changes, or one that rewrites a file, goes to the Lead as a question with the counts
before the build. Success: per file, the causes with their counts, and what was changed or why nothing was.
