# Background-task notice shows in the owner's phone chat

Status: started 2026-12-11 by the Lead.

## Owner's words

Passed by «L: Zhratva» on the owner's ask, 2026-12-11 ~08:30: «Передай дев кіт ліду що вилізла така херня».

## What happened

The owner's phone screenshot (`plans/bg-notice-in-chat-phone.jpg`) of the «L: Zhratva» chat in Claude on the phone
shows the raw host text of a background-task completion notice as a chat entry: «[SYSTEM NOTIFICATION - NOT USER
INPUT] This is an automated background-task event, ...», then the task id, the tool-use id, the .output path and the
command. Source: the Lead ran `tools/app.ps1 start` with `run_in_background`; its completion notice rendered in the
owner's chat as if it were a message. The Lead then sent a one-line status and ended the turn.

## Task

1. Find the cause: when and why the host shows this notice as a chat entry on the phone (Remote Control view) -
   every background Bash/PowerShell completion, or only some (for example a notice that arrives while the session is
   idle and starts a new turn). Use transcripts of «L: Zhratva» and this Lead around that time.
2. Record the checked behaviour in `plugins/dev-kit/claude-facts.md` through the facts-keeper.
3. If dev-kit can keep these notices out of the owner's view (a rule for leads and sessions the owner talks with,
   a hook, another way to wait), build the smallest fix; if not, say so and record the limit.

## Success criterion

The cause is checked and written as a fact; either a fix stops the notice reaching the owner's chat in the case
seen, or the fact says it cannot be stopped from the plugin and why.

## Findings (2026-12-11, investigator, opus)

Confirmed in `C:/Users/korov/.claude/projects/C--Users-korov-MyRepositories-Zhratva/66f76599-2ea1-4f30-a17e-5ff582dac81a.jsonl`:
- Line 350 (07:23:54Z): the `b3ffeklme` completion (`tools/app.ps1 start` run in background) arrived while a turn was
  running (owner «Так» at 07:23:53Z, line 331). It is stored as `type:"attachment"`, `attachment.type:"queued_command"`,
  `commandMode:"task-notification"`. Its `rendered` field carries the host's «[SYSTEM NOTIFICATION - NOT USER INPUT]»
  prefix. The phone's input box showed «Поставте в чергу», i.e. the item sat in the queue.
- Notices that arrive while the session is idle are stored as `type:"user"` and start a turn (lines 549, 847, 937).
- No plugin file or hook writes the prefix; Claude Code 2.1.341 adds it. 94 transcripts of the last 3 days carry it.

Assumed (not checked): Remote Control shows a queued item on the phone as a pending chat entry with its raw text; only
notices that land mid-turn appear. The tool-use id on the phone does not match line 350, so how the phone item is built
is unknown.

Plugin-side options (assumed): a hook cannot strip the text. Leads could run short commands in the foreground, or wait
with Monitor, so no notice lands mid-turn.

Cheapest check that settles it: a live test with the owner's phone open on one session: a short background command that
finishes mid-turn, and one that finishes while the session is idle; see which shows as a chat entry.

Spend: ~1% of the weekly limit, estimate; API: 0 USD

## Live test and outcome (2026-12-11)

Session «Interaction: Службовий текст на телефоні» (11b515ce-756a-431d-a6b6-b18171afc1a7), owner watching on the phone:
A (notice lands mid-turn, stored as queued_command, line 151) - not shown; B (notice wakes an idle session) - not shown.
So the mid-turn guess is disproved; the trigger is unknown (untested guess: the owner's own message queued at the same
moment). Recorded as a `doubtful` fact in `plugins/dev-kit/claude-facts.md` ("Phone app"). No fix built: the host adds the
text, no hook can strip it, and no rule targets a known trigger.

Status: done.
Spend: ~2% of the weekly limit, estimate; API: 0 USD
