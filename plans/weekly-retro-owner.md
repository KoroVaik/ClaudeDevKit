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

## Agreed in the talk (2026-11-29, not yet approved as a plan)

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

Still open: weekly collection from the change history (files fixed again and again for bugs = weak architecture);
the owner said to come back to it.
