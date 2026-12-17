# Retro: what it changed and whether it helped (read-only analysis, 2026-12-17)

Sources: item files `~/.claude/rules-kit/sets/<set>/items/*.md` (parsed by a scratch script, `C:/Users/korov/.claude/jobs/ea97abbd/tmp/items.py`, q2.py-q5.py),
`~/.claude/rules-kit/done.jsonl`, the records store (`plugins/dev-kit/bin/dev-kit-records sql "..."`, schema `plugins/dev-kit/scripts/records/schema.sql`),
`~/.claude/spend-kit/experiments-state.json`, `git log --grep`. Nothing was run that changes state.

Basics (confirmed):
- The retro ran first on 2026-11-22 (`SELECT project,COUNT(*),MIN(first_ts) FROM sessions WHERE name LIKE 'Retro:%'`: ClaudeDevKit 24, Zhratva 23, Prishch 19, Job 15 sessions; Job from 12-02). So "last 30 days" (since 11-17) = the whole history; I also give the last 14 days (items first seen from 12-03).
- Items are stored per rule set (the owner of the file at fault), the project is the `from:` line. 176 of the 438 item files are `edit-<date>-<hash>` / `check-<hash>` items made by `rules-kit sweep` / `change` (a check of a rule commit, not a problem) and have no `from:`; they are counted separately (section 1b).
- Status in an item file is its CURRENT status. A check verdict is only a `- check:` line (24 in all, `grep -h "^- check:" sets/*/items/*.md`). Verdict counts: worked 9, did not work 2, not met yet 13. Nobody ever wrote `needless` (0 mark lines, 0 `needless` in done.jsonl), and 1 revert exists (`global/status-after-open-question`, 2026-12-08; done.jsonl: `reverted` 1). `git log --all --grep=retro-revert` is 0 in all four repos. So "not met yet" below means: status `fixed` with no later `worked` mark (the retro never closed it), not a recorded verdict.
- Cause kinds are the item `- kind:` line. Old items carry the set name as kind (`dev-kit rule` etc.); they go to "other".

## 1a. Problem items per project (by `from:`; edit-/check- items excluded)

Whole history (= last 30 days; the last-30 table is identical but for 1 ClaudeDevKit item):

| project | items | worked | did not work | fixed, not met yet | needless | reverted | handed | waiting | expired | rejected | no-fix | parked | second-try |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ClaudeDevKit | 124 | 28 | 2 | 47 | 0 | 1 | 17 | 17 | 2 | 4 | 7 | 1 | 1 |
| Zhratva | 84 | 3 | 0 | 9 | 0 | 0 | 48 | 12 | 3 | 2 | 7 | 0 | 0 |
| Job | 98 | 3 | 0 | 5 | 0 | 0 | 51 | 30 | 3 | 4 | 2 | 0 | 0 |
| Prishch | 19 | 1 | 0 | 2 | 0 | 0 | 12 | 2 | 2 | 0 | 0 | 0 | 0 |

(An item can fall in two columns: "did not work" and "reverted" overlap the others.) Command: `python -X utf8 q2.py` over the item files.
Last 14 days (first seen 12-03 or later): ClaudeDevKit 69 items (worked 13, fixed/not met 20, handed 14, waiting 15); Zhratva 64 (worked 1, fixed 9, handed 35, waiting 12); Job 93 (worked 3, fixed 5, handed 48, waiting 30); Prishch 10 (handed 9).
Job's items almost all date from December (96 of 98 first seen in 2026-12): its retro began 12-02.

By cause kind (whole history; last 14 days in brackets):

| project | no rule | ignored rule | one-off | code bug | sign-gap | other set | other (old set-name kinds, docs run, owner check) |
|---|---|---|---|---|---|---|---|
| ClaudeDevKit | 9 (6) | 12 (8) | 13 (13) | 14 (11) | 0 | 8 (0) | 68 (31) |
| Zhratva | 25 (20) | 10 (7) | 11 (10) | 6 (4) | 1 (1) | 25 (20) | 6 (2) |
| Job | 28 (25) | 19 (18) | 16 (16) | 11 (10) | 0 | 23 (23) | 1 (1) |
| Prishch | 6 (2) | 0 | 2 (0) | 4 (4) | 0 | 6 (4) | 1 (0) |

Read: about half of Zhratva, Job and Prishch items end `handed` (task, defect or another set), only 1-3 of each are `worked`. Only ClaudeDevKit has many fixes that reached `worked` (28). The `sign-gap` kind was found twice in all history.

Whole-store action counts (`done.jsonl`, all sets): handed 117, worked 79, fixed 18, expired 11, parked 8, out-of-turn retro 3, second try handed 2, reverted 1 (`python -I` Counter over `action`).
Fix commits: `git -C <repo> log --all --grep=retro-fix`: ClaudeDevKit 7, Zhratva 4, Job 6, Prishch 2 = 19 (plus fixes made via Lead tasks, not counted).

## 1b. Rule-edit check items (no project; `edit-*` and `check-*`)

174 items. By set, `n / worked / fixed-no-verdict`: dev-kit 44/9/34, Job 39/7/32, agent-kit 20/8/11, Zhratva 20/11/9, rules-kit 19/8/11, pc-kit 14/4/9, web-kit 9/0/9, spend-kit 3/1/2, unity-kit 2/0/2, ClaudeDevKit 2/2/0, global 1/0/1, Prishch 1/0/1. Only 25 of these 174 ever got `worked`; the rest are the "check" the retro owes and has not closed. The check lines are `sweep` rows 98, `session` rows 79 (`grep -h "^- change:" ... | awk -F' [|] ' '{print $2}'`).

## 2. `task:` lines (hooks/scripts/checks handed to Managers)

- Items ever marked `handed` (a `- mark: ... | handed` line), problem items only: 109 (by `from:` ClaudeDevKit 19, Job 43, Zhratva 38, Prishch 8, rules-kit 1; `q3.py`).
- By cause kind: `ignored rule` 20, `no rule` 20, `one-off` 6, `other` 1 (these carry or may carry a `task:` for a hook/script/check); `code bug` 29 (defect, not a Manager task); `other set` 33 (moved to another set). The `task:` note is linkable only by the string `(item <set>/<key>)`, which exists on 2 mark lines (`ai-attribution`, `talk-question-no-context`): the link was added late, so the rest cannot be traced to a Manager by the item files.
- Built (confirmed): items that received a `change:` line with source `handed` (what `rules-kit change --item` writes when a Manager reports): 14 lines on 13 items, all dated 2026-12-13 to 12-17: agent-start-rules-weight, puzzled-marks-reads-reports, sleep-poll-under-limit, unclear-question-wording, estimates-far-over-real, silent-turn-launch-line-false-catch, talk-reasks-settled, reviewer-parses-transcripts-by-hand, weak-code-retro, headless-png-rereads, recipe-agent-command-shape, recipe-rules-timeout-utility, talk-question-no-context. So at most 13 of 109 handed items (12%) have a record that something was built; 96 have none (built without link, defect left open, or never built: not checked, would need each project's BACKLOG and git log).
- Did the targeted problem drop afterwards: NOT measurable. All 13 built tasks landed 12-13 or later (4 days at most of data). Only 3 of the 13 keys exist in `problems.cause` at all (`talk-question-no-context`: 1 `reask` row before the fix, 1 `seen:` after; recipe-rules-timeout-utility: 2 `failed_calls` rows, both before). Query: `SELECT cause, ... FROM problems WHERE cause IS NOT NULL` joined in python to the fix date. Not checked: the other 10.
- Related, confirmed: `tool_denied` on Bash (the `helper-commands-without-utf8` fix, `fix:` 2026-12-07, plus `profile-python-without-utf8` 12-02): rows per session in the four projects 0.69 (383 rows / 554 sessions, 11-19..12-06) -> 0.49 (193 / 392, 12-07..12-17). A 29% drop, but the kind is broad (all Bash refusals), so I do not credit it to one fix.

## 3. Spend experiments (spend-kit two-variant)

- 4 types, 1029 picks logged (`wc -l ~/.claude/spend-kit/experiments.jsonl`); all four decided (`experiments-state.json`):
  - `dev-kit:coder`: opus-low won, 18 runs each, 712k vs 1.0M units per run, signs per run 1.3 vs 1.7 (retro 2026-12-03).
  - `dev-kit:reviewer`: opus-low won, 58 runs each, 126k vs 218k, signs 0.57 vs 0.71 (12-08).
  - `manager`: opus-low won, 46-47 runs, 1.4M vs 3.1M, signs 0.30 vs 0.43 (12-08).
  - `rules-kit:rule-reviewer`: sonnet-high kept: opus-low 147k vs 207k units but 0.22 vs 0.11 signs per run, 55 runs (12-08).
  - Picks after the decision: coder opus-low 177 runs, reviewer opus-low 270, manager opus-low 185, rule-reviewer sonnet-high 217 (`SELECT type,variant,COUNT(*) FROM experiments GROUP BY ...`): the override went on counting.
  - 3 alarm marks fired (reviewer sonnet-high, manager opus-medium, rule-reviewer opus-low) at runs 56/45/53.
- Quality: only a proxy was checked, "signs per run" = the session's re-asks and failed checks (`plugins/spend-kit/scripts/spend.py:115-126`, `signals.run_signs` / `session_signs`). No output-quality review of the helpers' answers. One investigator sample (`docs/findings/model-choice-experiments.md`) was judged by one owner "Так". The signs count is small (0.1-1.7 per run) and a winner with fewer signs is not shown to be significant (not checked: no variance test).
- One item `experiment-*`: `spend-manager-experiment` (sets/*/items). Retro's own rule says the winner = fewer units unless signs per run are higher (`plugins/rules-kit/skills/retro/SKILL.md:71-73`), so quality can only veto, never show a gain.

## 4. Problems per session by week (store; four main projects)

`sessions` = sessions with first_ts in the week; counts from `problems` by week of `ts` (query `WITH s AS (...first_ts week...), p AS (...ts week, kind...) SELECT ...`). Derived kinds (`cold_cache`, `tool_denied`, `long_wait`, `compaction`, `api_error`, `wake_failed`) are computed from raw rows for all weeks (derive.py:1-30). The retro-scan kinds (`repeated_call`, `failed_calls`, `redone`, `reask`, `dup_*`, `token_spend`, `agent_report`) exist only from 2026-11-30 (min ts 12-02/12-03), so there is no "before" for them. Week of 12-14 is 4 days.

ClaudeDevKit (sessions; per session: cold_cache / tool_denied / retro-scan kinds / all):

| week | sessions | cold | denied | wake_failed | retro-scan | all |
|---|---|---|---|---|---|---|
| 11-09 | 30 | 0.43 | 0.43 | 0 | 0 | 0.93 |
| 11-16 | 101 | 0.46 | 0.35 | 0 | 0 | 0.81 |
| 11-23 | 129 | 0.42 | 0.67 | 0.16 | 0 | 1.32 |
| 11-30 | 83 | 0.43 | 0.49 | 0.24 | 2.8 | 5.0 |
| 12-07 | 118 | 0.42 | 0.31 | 0.29 | 2.6 | 5.2 |
| 12-14 | 50 | 0.52 | 0.66 | 0 | 1.8 | 3.8 |

Zhratva:

| week | sessions | cold | denied | wake_failed | retro-scan | all |
|---|---|---|---|---|---|---|
| 10-26 | 10 | 5.2 | 6.5 | 0 | 0 | 13.4 |
| 11-02 | 30 | 2.1 | 1.2 | 0 | 0 | 3.9 |
| 11-09 | 47 | 1.7 | 0.5 | 0 | 0 | 2.4 |
| 11-16 | 57 | 2.0 | 0.5 | 0.07 | 0 | 2.8 |
| 11-23 | 54 | 1.5 | 1.9 | 0.5 | 0 | 4.3 |
| 11-30 | 45 | 1.4 | 0.7 | 0.6 | 13.3 | 18.8 |
| 12-07 | 73 | 0.64 | 0.62 | 0.64 | 6.8 | 10.3 |
| 12-14 | 43 | 0.81 | 2.0 | 0.21 | 10.8 | 16.7 |

Job:

| week | sessions | cold | denied | wake_failed | retro-scan | all |
|---|---|---|---|---|---|---|
| 11-16 | 8 | 0.25 | 0 | 0 | 0 | 0.9 |
| 11-23 | 14 | 0.5 | 0.79 | 0 | 0 | 1.4 |
| 11-30 | 33 | 0.58 | 1.09 | 0 | 3.9 | 7.2 |
| 12-07 | 78 | 0.77 | 0.94 | 0.09 | 5.6 | 10.5 |
| 12-14 | 15 | 1.4 | 1.5 | 0 | 15.8 | 25.9 |

Prishch:

| week | sessions | cold | denied | wake_failed | retro-scan | all |
|---|---|---|---|---|---|---|
| 11-09 | 18 | 1.7 | 0.44 | 0 | 0 | 2.2 |
| 11-16 | 10 | 2.5 | 0.7 | 0 | 0 | 3.3 |
| 11-23 | 42 | 2.2 | 1.9 | 0.38 | 0 | 4.6 |
| 11-30 | 17 | 1.1 | 0.18 | 0 | 0.06 | 1.4 |
| 12-07 | 12 | 1.4 | 0.33 | 0 | 1.0 | 2.9 |
| 12-14 | 3 | 3.3 | 0 | 0 | 0.3 | 3.7 |

Read:
- Derived kinds per session: Zhratva `cold_cache` fell 2.0 (11-16) -> 0.64-0.81 (12-07, 12-14); Prishch fell 2.2-2.5 -> 1.1-1.4 (but 3.3 in a 3-session week). ClaudeDevKit flat (0.42-0.52). Job rose (0.25 -> 0.77 -> 1.4). `tool_denied` flat or noisy (ClaudeDevKit 0.31-0.67; Zhratva 0.5-2.0).
- The peak in week 11-23 (denied, wake_failed, api_error) is not a retro effect: it matches the PC outage / limit weeks (not checked; no record read).
- Whether the drop in Zhratva/Prishch `cold_cache` is due to retro fixes is NOT shown: no item has `cold_cache` in `points:` (only 2 items have a `points:` line at all, both spend-experiment items), and `long-lead-session-spend` (Prishch, 91 cold_cache rows, 11-15..11-30, status known, not fixed) never got a fix.
- Retro-scan kinds per session did not fall (ClaudeDevKit 2.8 -> 2.6 -> 1.8; Zhratva 13.3 -> 6.8 -> 10.8; Job rising). Their sources, such as `dup_shared` (1286 rows) and `agent_report` (372 rows), are mostly detector output with status `new` and no cause. See section 6.
- Retro coverage of the store: 7179 of 7849 problem rows are `status='new'` (`SELECT status,COUNT(*) FROM problems GROUP BY status`); only ~7% have a `cause` (`SUM(cause IS NOT NULL)`: ClaudeDevKit 121/1503, Zhratva 67/3241, Job 137/1525, Prishch 135/546). The retro works from item candidates (messages, talk, parts, packets); most store rows are never read as individual rows.

## 5. What the retro costs vs what it saved

Cost (confirmed, `spend_rollup` joined to `sessions` where `name LIKE 'Retro:%'`; list-price USD of the store; helper runs are the `helper_run=1` rows, i.e. its message-reader, rule-reviewer, approver, replayer, talk-reader, part-reader, facts-keeper):

| project | Retro sessions with spend | main session USD | helpers USD | total USD | share of project spend since 11-19 |
|---|---|---|---|---|---|
| ClaudeDevKit | 19 | 30.15 | 44.96 | 75.11 | 4.0% (of 1889) |
| Zhratva | 19 | 22.42 | 33.98 | 56.40 | 2.4% (of 2383) |
| Job | 15 | 21.02 | 30.65 | 51.67 | 6.5% (of 797) |
| Prishch | 15 | 8.65 | 9.37 | 18.02 | 2.5% (of 727) |
| all | 68 | 82.2 | 119.0 | 201.2 | about 3.4% |

By week (all retro sessions): 11-23 USD 27 (1.5% of the week's 1770), 11-30 USD 33 (3.5% of 941), 12-07 USD 87 (6.1% of 1410), 12-14 USD 55 (8.1% of 678, 4 days). In units 18M, 21M, 61M, 36M against a weekly limit of about 540-740M units (`SELECT start,pct,units,limit_units FROM weekly`): about 3-8% of the weekly limit. Helpers are 59% of retro cost; `rules-kit:rule-reviewer` alone USD 64 (32%), then message-reader 14, talk-reader 12, approver 10, replayer 10.
Not counted (so the real cost is higher): the Lead's wakes and merges for the retro, Managers built from `task:` lines, the Docs sessions, the `rules-kit scan` itself (a script, no model).

Saved (what a record shows):
- The retro writes `--saves <% of weekly limit per week>` on a change. Only 8 change lines carry one (`grep -H "^- change:" ... | awk -F' [|] ' '$4!="-"'`): 0.3 (posting-scorer-saves-through-shell), 0.3 (retro-one-reader-per-packet), 0.01+0.01+0.02+0.002+0.01 (the five `deep-analysis-cost` lines: pick run less often), and 0.5 (a session edit, `edit-2026-12-14-4db1cb4`). Sum 1.15% of the weekly limit per week, 0.65% from the retro's own changes. These are the retro's estimates, never measured afterwards.
- Against that, the retro's own running cost is 3-8% of the weekly limit per week. So by the records the retro's saving claims are 5-10 times smaller than its cost. Quality fixes (not spend) are not counted in this comparison, only the 19 retro-fix commits and ~86 `worked` items.
- Spend experiments are the one place with measured numbers: opus-low runs cost 43-55% fewer units per run than the old variant (coder 712k vs 1.0M, reviewer 126k vs 218k, manager 1.4M vs 3.1M). Whether this saved the limit in total is not computed (not checked: share of helper spend that moved).

## 6. Problems that keep coming back despite fixes

The store links too few rows to causes to answer this by cause key:
- Only 10 cause keys with a `fix:` line also exist in `problems.cause` (python join `q5.py`). Repeats after the fix date: `restart-per-version-bump` 1 (cold_cache, L: Prishch, 1 session), all 9 others 0. Items' own `seen:` lines after the first fix date: 9 of 276 fixed items (`q4.py`), each 1-2 lines: `claim-without-mechanism-check` (2 more sightings, 12-08..12-14, status no-fix), `talk-question-no-context` (1), and 7 `check-*` items of 11-26/27 (1 each).
- The honest reading: either the fixes hold, or a repeat is not logged against the item. The retro's step 1 query only reads `status IN ('new','known')`, so a repeat of a `fixed` item would not be grouped to it (`SKILL.md:83-86`). Not checked whether a recurrence is merged under the same key by `retro_items.py`.

Closest proxy, repeating (kind, place) groups since 11-19 (store, `GROUP BY kind, place`), with the item state:

1. `tool_denied / Bash`: 601 rows, 306 sessions, 27 days; 18 with a cause, 12 `fixed`; items `helper-commands-without-utf8` (fixed 12-07), `profile-python-without-utf8` (12-02). Per week (four projects) 51, 251, 85, 80, 113. Rate per session fell 0.69 -> 0.49 after 12-07; still recurring.
2. `dup_shared / jargon.md` (112) and `profile.md` (98): same-file reread detector. Cause `numbered-round-flagged-redone` (62 rows, `known`, not fixed, detector false positive) covers part. No fix item for the rest.
3. `dup_launch / dev-kit:question-reader` (105, 40 sessions) and `dev-kit:reviewer` (58): no cause, no item (status `new`).
4. `agent_report` / Job (103), global (92), dev-kit (85): 372 rows, 1 with a cause; no item.
5. `reask` (142 rows, 72 sessions, 16 days, 17 with a cause, 5 fixed): items `talk-reasks-settled`, `talk-question-no-context` fixed 12-13..12-16; weekly 34, 79, 22 (last week partial) - not yet judgeable.

Others: `wake_failed / L: Zhratva` 76 rows (item `lead-wake-failed`, `known`, 37 rows on one day 12-13, not fixed); `token_spend` 149 rows (24 caused, 5 fixed: `coder-sonnet-spend`, `posting-scorer-saves-through-shell`, `spend-usual-amounts-workers`; each had 0 repeats after its fix in the store).
At item level the repeat that matters is not "fixed and came back" but "not fixed at all": 61 items `waiting` (Job 30, ClaudeDevKit 17, Zhratva 12), 129 `handed`, and `long-lead-session-spend` (91 rows, Prishch, 11-15..11-30; known).

## Not checked
- Whether the 96 handed items without a `change: handed` line were actually built (each project's BACKLOG/git/tasks).
- The cause of the 11-23 week peak (outage vs rule effect) and the post-fix drop of Zhratva `cold_cache`.
- Statistical significance of the experiments' sign counts; quality of helper outputs beyond signs.
- A fixed item's repeat logged under another key; the `retro_items.py` merge rule for repeats.
- Retro cost outside the `Retro:` sessions (Lead wakes, Managers, Docs).

Confidence: medium-high on counts (read from files and the store); low on "did it help": the data carry no before/after link between a fix and its problem for all but a handful of items.
