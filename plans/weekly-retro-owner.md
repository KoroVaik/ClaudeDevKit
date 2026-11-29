# Who starts and closes the weekly retro session

Status: discussion started 2026-11-29 by L: ClaudeDevKit, on the owner's request relayed from «Retro: тиждень».

## Now

The weekly retro starts from the SessionStart hook (`retro-start.py`, `retro.py` `weekly_start`, `only_when_due`, once
in 7 days) with any new session. Nobody closes the old weekly retro session: no rule found, so the owner closes it by
hand.

## Options to discuss

- Owner's idea: the Lead starts the weekly retro, so it knows the session and closes it itself.
- «Retro: тиждень»'s view (not approved by the owner): keep the hook start and make a new run close the previous
  weekly retro session; the Lead way ties the retro to a live, free Lead and spends its tokens.

Owner confirmed (2026-11-29): the goal is that the old weekly retro session does not hang; who closes it is decided
in this talk.

Checked 2026-11-29: the hook start (`retro.py:2224`) records no session id; the weekly retro skill never ends by
itself (it talks with the owner); the Lead already closes sessions with `claude stop <id>` and closes the weekly docs
session on its `ГОТОВО` (`project-lead` SKILL.md:1183); the Lead has no weekly timer of its own.

The owner wants both talked over. The outcome goes into «Owner's approval» below.

## Owner's approval

Owner, 2026-11-29, after the short plan «Ретро по проєктах»: «запусти саба аналізатора ідеї і якщо все ок - даю згоду
на виконання». The independent review said «ok with small fixes»; the fixes below are build details that keep every
agreed point, so the yes holds. The owner also said every idea gets a second review later.

Short plan the owner saw:
1. Each project collects its own problem and spend signs, with sessions without result and files that break often.
2. The project's Lead starts and closes its retro when enough records piled up; a cause in another project's rules
   is passed to its owner with its urgency.
3. The owner does not see retro fixes; a question appears in the Lead's status only when the retro could not cope.
4. No weekly retro session: every 3 days the Lead offers the project's report; Pult makes one for all projects.
5. The retro watches where a run got more expensive and always looks for a saving on the biggest consumer.

Agreed points in detail:

The owner chose to redesign the retro from the start, project by project («щоб не розхльобувати існуючу кашу»).

1. Collection per session, by script, no model: the owner's corrections (written by the session itself into the
   notes file, and caught by the script from his words; both ways), sessions with waste signs (re-ask rework, step
   redone, duplicate reads, model mismatch), the current scan signs, and a new sign «session without result»: a
   Manager the Lead ended `stopped` without a merge, or a task started again in a new session. Every record goes to
   the project where it happened. The collection only records; it never fixes. Later (not now): auto fixes in the
   daily run.
2. Each project has its own retro, which reads only its project's records. It starts when enough records piled up,
   not by a timer; its Lead starts it and closes it on its «готово» (replaces the SessionStart hook start).
3. A cause in a rule another project owns (a plugin, the global rules) is passed out as a record with its urgency
   into the owner project's records. The owner project decides how and when. A critical one: the owner project's Lead
   is told; a helper always takes the item first; if it is big (more than one file, or needs a check in a live
   session), the helper says so and the Lead starts a full session. No out-of-turn retro runs.
4. A fix: the retro finds the rule line at fault, writes the fix; another helper checks it and replays it on the
   past sessions with the problem; if the problem repeats within a week, the fix is reverted (as now).
5. The owner sees retro fixes nowhere by default. When the retro needs his decision (a fix failed twice), the
   question goes into a separate questions section of the Lead's status.
6. The weekly session «Retro: тиждень» is removed. Instead, every 3 days the Lead asks whether he wants the retro
   report; on yes a helper makes a report file of that project for the last 3 days, the Lead sends it. Pult can make
   the same report for all projects. Spend in the report: per session data kept by day, shown as a share of the weekly
   limit for the last N days (needs a «last N days» filter and a per-project filter in spend-kit stats).
7. Spend signs for the project retro: its share of the limit compared with the previous period; the cost per run of
   each helper/skill that grew; and always its biggest consumer, for one concrete saving tested with the existing
   two-variant experiments.

8. Every 3 days a script reads the project's change history and finds files fixed again and again for bugs (third
   time in a month): a record «maybe weak code structure here» for the project retro. The owner: every idea gets a
   second review later anyway («всеодно всі ідеї будуть проходить повторне ревью потім»).

Build details from the independent review (2026-11-29; they keep the agreed points):
- Waker: nothing on a clock exists in a Lead. The Pult watcher (or a script it runs) checks each project: «enough
  records», a critical record, the 3-day report offer, the 3-day history scan; it writes a due flag and messages the
  Lead. A Lead reads the flag and the critical records at its start and after a restart (a message to a stopped Lead
  is lost, `project-lead` SKILL.md:1106). Name the script and the «enough» threshold in the build.
- Due means: enough new records, or a revert request («поверни»), or a fix waiting for its check, or a `reverted`
  item waiting for its second try (today's `retro_due`, `retro.py` module doc «Run file»), so quiet projects still
  check and revert old fixes.
- The Docs gate: whatever starts the retro still writes `runs/<project>.json` with the same keys
  (`docs_weekly.py:199,224-229`), and the Lead checks `docs.json` before it starts a retro.
- Routing stays by the owner of the rule set: a project's own set gets its own records; plugin and global sets stay
  with ClaudeDevKit; records from projects with no Lead (Pult, the home folder), the `claude app` findings and the
  experiment alarms and results go to ClaudeDevKit, as now (`retro.py` ~90-95).
- Kept as they are: the daily full scan (script candidates, the Claude version line, the weekly facts re-check line,
  the pull of spend findings), the facts re-check and facts-keeper in ClaudeDevKit's retro, the spend cap
  (`rules-kit budget`).
- A critical item's helper uses the same approver, replay and spend cap as a retro fix; if it cannot, the item stays
  a record until the Lead starts a session.
- Spend data: add to `spend-kit stats` a per-project filter (sessions, helpers, skills) and a «last N days» window;
  `daily` keeps only 14 days (`spend.py:308`) and has no helper or skill split, so either keep per-project per-day
  helper/skill units or limit «the previous period» to what is kept.
- «Session without result»: count a `stopped` Manager only with no merge and no successor (`replaced`,
  `predecessor` in `sessions.py` are normal handoffs); count a repeat only by the same task file, never by title.
- The change-history scan must tell `retro-fix:` commits from bug fixes and define a bug fix; try it on the
  ClaudeDevKit history first.
- Skills to change: `rules-kit` retro and weekly-retro (removed), `retro.py` hook start and `weekly_start` (removed),
  `project-lead` (start/close retro, questions section from the retro, the 3-day report offer; today a fix that failed
  twice is parked with no owner ask, SKILL.md:1168-1185), Pult (all-projects report on request), `spend-kit`.

## Build (M: retro per project)

Spend: ~0% of the weekly limit, estimate; API: 0 USD (updated as steps land).

Code map: `.claude/helper-notes/retro-map.md` (local). Steps, each merged alone with its own bump:
1. spend-kit `stats --project` and `--days N` (spend data for points 6-7).
2. New records in the scan: owner correction, session without result (2a); change-history scan, spend signs (2b).
3. `rules-kit due` flag file and `rules-kit start` for the Lead; hook start and out-of-turn spawn removed; run file keys kept.
4. Pult watcher calls `rules-kit due`, wakes the Lead; all-projects report on request.
5. project-lead and retro skills: flag read at start, start/close retro, questions section, 3-day report offer, critical item helper.
6. Weekly retro removed; `weekly` report becomes `rules-kit report --project --days 3`.

Progress:
- Steps 1 and 2a done (spend-kit 0.1.10, rules-kit 0.1.6), reviewed, repeat rule fixed.
- Step 2b done (rules-kit 0.1.7): `rules-kit signals`; zero weak spots on this repo history, spend part tested only on a stub.
- Steps 3-6 done (rules-kit 0.1.8, dev-kit 0.1.154, pult 0.1.45): due flag, Lead start/close, Pult wake, report, weekly retro removed (Lead yes to delete the skill). Reviewed; full suite 1061 OK.
- Open for the owner later: all-projects report default 7 days in hub.md; retro questions live as a subsection of the open questions.
