# Retro coverage map checked against the real records store

Window: current = 2026-11-17..2026-12-17 (30 days); previous = 2026-10-18..2026-11-16. Store: `dev-kit-records sql` (read only), run 2026-12-17.
Spend unit = `spend_rollup.units` (tokens x model_weights, `kind='units'`: opus 1.5, sonnet 1.0, haiku 0.33; input 1, output 5, cache read 0.1, 5m write 1.25, 1h write 2.0; checked: `select * from model_weights where kind='units'`). MU = million units. Total current = 3343 MU (about 6098 USD list price, `sum(usd)`), previous = 2685 MU (4440 USD): +24%.
Main-session part (helper_run=0) 2352 MU (70%); helper runs (helper_run=1) 991 MU (30%).

## 1. Spend share per kind of work

A session is classed by the last title prefix in `sessions.name` (L: Lead, M: Manager, Discuss:/Обговорення:, Retro:/Ретро:, Docs:/Документація:, C:, P:, Scheduled:/daily/weekly). Query: `with k as (select session_id, case when name like 'L:%' ... end kind from sessions) select kind, sum(units) ... from spend_rollup r left join k using(session_id) where day>='2026-11-17' group by kind, helper_run`. A helper's spend is counted under its parent session (the rollup keeps `session_id` of the parent, `helper_run=1`) - this confirms the "not verified" item of the map: subagent cost IS attributed to the parent session.

| Kind (by session title) | main MU | helper MU | total MU | share | sessions |
|---|---|---|---|---|---|
| C: (Zhratva catalogue work; e.g. "C: Наступні категорії каталогу", 92 MU alone) | 366 | 413 | 779 | 23.3% | 151 |
| M: Manager/task | 455 | 301 | 756 | 22.6% | 319 |
| L: Lead | 572 | 20 | 592 | 17.7% | 101 |
| Discuss: / Обговорення: | 404 | 92 | 496 | 14.8% | 157 |
| P: (project main sessions, e.g. "P: Zhratva", "P: Prishch") | 317 | 12 | 329 | 9.8% | 25 |
| Retro: / Ретро: | 61 | 90 | 151 | 4.5% | 82 |
| Scheduled / daily / weekly | 88 | 23 | 111 | 3.3% | 30 |
| other (untitled, no prefix) | 77 | 22 | 99 | 3.0% | 151 |
| Docs: / Документація: | 11 | 17 | 28 | 0.8% | 14 |

Trend vs previous 30 days: NOT comparable per kind. In the previous period 2387 of 2685 MU sit in sessions with no such prefix ("other" 1625 main + 762 helper), because the naming scheme is new. Query: same CTE with `day>='2026-10-18'`. Only the total (+24%) and helper share (32% -> 30%) are comparable. The meaning of `C:` and `P:` was read only from session names (not checked in docs).

### Lead turns by origin (main sessions of all kinds, current 30 days)
Each assistant message is attributed to the last non-result user turn of its session (window query `lead(ts) over (partition by session_id)`; script `C:/Users/korov/.claude/jobs/ea97abbd/tmp/wake.sql`). This covers all main sessions, not only Leads.

| Turn origin | turns | messages | MU | share of all spend |
|---|---|---|---|---|
| owner (`turn_origin='human'`) | 5925 | 16421 | 669 | 20.0% |
| peer mail (`turn_origin='peer'`, `from_kind` ВІДПОВІДЬ/ВКАЗІВКА/ГОТОВО/ПИТАННЯ/...) | 3065 | 11936 | 594 | 17.8% |
| untyped (empty `turn_origin`; mostly the first turn / continuations; not checked what they are) | 3513 | 17345 | 588 | 17.6% |
| task_notification (`is_task_notification=1`, background helper/shell finished) | 3039 | 12522 | 466 | 13.9% |
| scheduled (`schedule_wakeup`, `loop_wakeup`) | 226 | 767 | 30 | 0.9% |
| sdk / system / synthetic | 100 | 202 | 5 | 0.2% |

Wake-type turns (peer + task_notification + scheduled) = 1090 MU = 33% of all spend, more than owner-driven turns (20%). The map said these have no number; the data exists and the join runs in 5 s.

### Other kinds
| Kind | Spend | Query / source |
|---|---|---|
| dev-kit:coder | 347 MU (10.4%), 435 runs | `spend_rollup where helper_run=1 group by helper` |
| catalogue-judge (Zhratva own helper, not in the map) | 161 MU (4.8%), 206 runs | same |
| dev-kit:reviewer | 90 MU, 556 runs | same |
| dev-kit:investigator | 87 MU, 449 runs | same |
| rules-kit:rule-reviewer | 77 MU, 325 runs | same |
| dev-kit:core-engineer | 21 MU, 9 runs (105 USD: 2.3 MU per USD less than average, probably long-prompt tier; not checked) | same |
| web-kit designer/ui-tester/shot-taker/user/layout-checker | 17+17+11+8+5 = 58 MU | same |
| retro readers: part-reader 13, message-reader 8, talk-reader 6, replayer 6, approver 5 | 38 MU (1.1%), 1716 runs | same; per-type cost IS available (map gap 4 wrong on this) |
| general-purpose / other-repo-editor / recipe-worker / posting-scorer / rules-updater | 17 / 11 / 15 / 15 / 10 MU | same |
| Hook-injected context (`hook_additional_context`) | about 49 MU if all cached all turns (estimate), 3.8 M tokens once, 3225 loads in 445 sessions | `context_loads where dup=0` joined to main message count: `ch/4 * msgs * 0.1 * 1.5` |
| `instructions` (system prompt + CLAUDE.md + rules) | about 782 MU estimate (23% of all spend), 51 M tokens once, 12123 loads in 1022 sessions | same formula |
| `skill_listing` / `mcp_instructions_delta` / `agent_listing_delta` | about 87 / 124 / 44 MU estimate | same formula |
| Headless runs (`sessions.entrypoint='sdk-cli'`) | 32 MU (1.0%), 63 sessions | `sessions` join `spend_rollup` |
| Paid API calls (`api_calls`) | 64 USD, 3322 rows total; 2351 are Zhratva `ai-api batch-collect` sonnet = 61 USD; previous 30 days: no rows | `api_calls where ts>='2026-11-17'` |

The context formula is an upper-bound estimate: it assumes every turn re-reads the load at the 0.1 cache rate and ignores cache writes and compaction; the per-load rows also include re-injections. Mark as "estimate, not checked against real cache reads". The point stands: standing context is far larger than hook text.

## 2. Which quality data is filled

| Source | Rows | Filled? | Note |
|---|---|---|---|
| `problems` | 7846 | yes, wide: cold_cache 1541, tool_denied 1324, dup_shared 1286, talk_check 646, wake_failed 528, agent_report 372, packet 361, dup_launch 315, repeated_call 288, redone 237, token_spend 149, reask 142, failed_calls 122 | `select kind,count(*) from problems group by 1`. Only `cost_units` filled for 8 kinds (token_spend, cold_cache, experiment_alarm, dup_launch, reask, redone, mismatch, token_waste). Rare/empty: no_result 2, weak_code 2, task_cancelled 1, task_redone 1, hook_refusal 6, long_session 4. Most kinds start 2026-12-02 (derive rules new), so no history before that. |
| `task_outcomes` | 321 | nearly useless as a quality signal: 319 accepted, 1 redone, 1 cancelled; only since 2026-12-02 | `select outcome,count(*) ...` (matches the `redone` rule: redone is recorded almost never; `problems.redone` 237 is derived from coder reruns instead) |
| `task_estimates` | 100 | filled, small | count only; compared with Manager time not checked |
| `experiments` | 1028 | filled for 4 types: coder (opus-low 177 / sonnet-high 19), reviewer (opus-low 270 / sonnet-high 58), manager (opus-low 185 / opus-medium 48), rule-reviewer (sonnet-high 217 / opus-low 55), since 2026-11-27. Row has only tool_use_id; outcome signs are not in the row (not checked where they are joined). Arms are very unbalanced (e.g. coder 177 vs 19). |
| `retro_done` | 239 | filled: handed 117, worked 79, fixed 18, expired 11, parked 8; one `reverted` | only "fix payoff" data in the store |
| `refusals` | 0 | EMPTY (the table for refused context moves; `move refusal` has no store data) |
| `live_events` | 37888 | decision 8608, problem 6594, wake_state 2224 etc.; no `start` kind (0 rows) so session launches are not stored as events |
| Owner message levels / talk scores | not in store | They live in `talk-scores.jsonl` in the project's retro folder (retro.py:703). Not checked what it holds. So a cost-vs-owner-level join is not possible in SQL today. |
| Helper result "used or not" | none | `helpers` has type, model, finished (5107 of 5152 finished), no result flag. Only indirect: `problems.agent_report` 372 (detail empty), `redone` 237 (all coder-on-opus-low). |
| `tool_calls.is_error` | 3227 of 118544 calls (2.7%), denials 793 | filled |
| `api_calls` quality | none | cost only |

Quality filled by kind: Owner/main (owner levels outside the store; `reask` 142, `talk_check` 646); Lead/Manager (task_outcomes, estimates, but accepted almost always); Helpers coder/reviewer/rule-reviewer (experiments, `redone`, `mismatch` 27); other helpers (only failed calls/dup); hooks (`hook_refusal` 6, `packet` 361 mixing failed calls and hook refusals); wake-ups (`wake_failed` 528 only for failed wakes); headless/API: none; context loads: none.

## 3. Biggest cost kinds with no quality data (top 5)

1. Standing context (`instructions`, skill/agent/mcp listings): about 1040 MU estimate, about 30% of spend, no usefulness signal at all.
2. Wake-type turns (peer mail 594 + task_notification 466 + scheduled 30 = 1090 MU, 33%): quality only `wake_failed`; no check whether a wake did anything (a task_notification turn with no tool call or short text).
3. Zhratva "C:" sessions and their helpers (779 MU, 23%; catalogue-judge alone 161 MU / 206 runs): no outcome rows (task_outcomes is by Manager session), no experiments, project-specific helper outside plugin sets.
4. dev-kit:investigator / catalogue-judge / core-engineer / web-kit helpers (investigator 87 + judge 161 + web-kit 58 + others, about 400 MU): no used/not-used signal, no experiments.
5. Discuss + P: main sessions (825 MU, 25%): quality only from the talk scores outside the store; no `problems` rows tied to outcome (no outcome concept for a discussion).
(Runner-up: Retro's own session and readers 151 MU, 4.5%: payoff via `retro_done` fixed/worked only.)

## 4. Three surprising facts

1. Wake and mail turns cost more than the owner's own turns: 1090 MU (33%) vs 669 MU (20%) for 5925 owner turns; mail turns (3065) average 194k units each vs owner turns 113k. Queries in section 1. The map's "wakes are unknown" gap is a join of two store tables.
2. Standing context dominates: by the upper-bound formula `instructions` loads (51 M tokens once across 1022 sessions, 12123 loads, about 4 loads per session) cost about as much as all Lead + Manager main turns. Retro reads none of it (context_loads unused). Even if the estimate is 2x too high it is still the largest single item. Not verified against cache_read totals.
3. Wake retries against the 5-hour limit: 528 `wake_failed` rows, 259 on 2026-11-27 alone, almost all note "hit your 5-hour limit" retried up to 24 times per session (top 5 notes have 21-24 repeats each; 187 distinct notes). Also repeated identical work: `dup_launch` 315 (16 MU), `dup_shared` 1286, `redone` 237 coder reruns (14 MU), `cold_cache` 855 rows with 360 MU of cost (reasons seen: tools_changed, previous_message_not_found with gap 182122 s).
Extra: the `experiments` arms are lopsided (coder opus-low 177 vs sonnet-high 19) and `task_outcomes` is 99.4% accepted, so neither separates good from bad; `token_spend` problems total 944 MU (149 rows, 28% of spend) and `experiment_alarm` 164 MU in 3 rows.

## Corrections to the map
- Map row 6/14: per-type helper cost IS in `spend_rollup.helper` (retro readers measured: 38 MU); only the retro spend-table does not show it.
- Map row 3/15: wake data (turn_origin, task_notification, wakeup_source) is filled and joinable; 15 `sdk-cli` (headless) sessions cost 32 MU, so row 15 is small; peer mail and notifications are the large part.
- Map row 11: context cost can be estimated from `context_loads` now; no retro code uses it (map claim holds).
- Not checked: `usage_readings`/`weekly` percent of limit; desktop/mobile/Chrome kinds (map row 20) - 49 `claude-desktop` sessions cost 142 MU (4.2%) by `sessions.entrypoint`, 35 `claude_app` problems rows; trend of `problems` kinds; contents of `talk-scores.jsonl`; how experiment signs are stored; per-wake "did nothing" rate.
