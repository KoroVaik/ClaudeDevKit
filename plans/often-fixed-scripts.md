# Scripts that are fixed again and again

Status: built 2026-12-23, ready to merge. Source: the retro of 2026-12-23 (item ClaudeDevKit/weak-code-scripts): each of these files had 3-7 fixes in 30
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

## Result

The sign's counts were too high: of its 26 "fixes" 10 are bug fixes (the word "fix" in a feature's or doc edit's subject
counts too; a backlog defect). Per file, real / counted: `retro.py` 4/7, `fixes.py` 2/6, `sessions.py` 2/4, `self_push.py`
1/3, `unchanged_line.py` 0/3, `values.json` 1/3. The causes below also use real fixes the sign missed.

| Cause | Past bugs | Change |
|---|---|---|
| The rule of a repeated call and of a doubled entry kept in two transcript walks (`retro_analyse.py`, `packets.py`) | 3: 45cfa5f, b90dac5, d2cf4811 | one `packets.repeatable`, doubled ids skipped in both; one test runs both walks |
| "Which branch is main" decided in four places | 2: 4187923a, 128e620 | all ask `fixes.main_branch`; tests on a `master` repo |
| A session has several ids and each command resolved them itself (`sessions.py`) | 7: f21e700b, eeb6d138, c840d453, 259be16e, ed8d7739, 1dc910ca, 5ed58063 | `resolve` knows the job's id, `marker_id` for every handoff action; one test runs every id through them |

Each new test fails on the old code. What differs in behaviour, only where the old copy still had the bug: plan updates
and doubled entries mark no part; a `master` repo's unmerged work is seen as unmerged; an old id of a moved session is found.

No change:
- `fixes.py`, `retro.py`: their other bugs are single cases, or their cause was already removed.
- `self_push.py`: its one shared bug is the session-id cause; `off --session` still changes one record (the skill uses `--name`).
- `unchanged_line.py`, `values.json`: no shared cause. The count line's form is matched in five scripts, but only one past bug
  touches it, and one shared pattern would make dev-kit's command depend on agent-kit.

Spend: ~0.3% of the weekly limit, estimate; API: 0 USD.
