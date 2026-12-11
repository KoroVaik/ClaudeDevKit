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
