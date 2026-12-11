# The Watcher dies silently; a finished task waited 46 minutes

Status: started 2026-12-11.

## Owner's words (2026-12-11, Lead chat)

«То ти записав проблему, що робота не злилась?»; «Тут більша проблема ще те, що ти не догадався це зробити сам. А мені
доводиться тобі напоминати про такі явно очевидні речі, що це проблема.»; «Коротше, шукай ідею свою перевіриш окремо ще
раз і даю approve на імплементацію.»; «Тоді давай адекватно все досліди, бо я бачу, тут дуже-дуже багато проблем
виникає в процесі розслідування, поки ми говоримо.»

## Checked facts (Lead's helpers, 2026-12-11)

- «M: Коли слати пуші» sent its ГОТОВО by `mail send` at 20:37 local; letter
  ~/.claude/dev-kit/claudedevkit-ff941a2990/mail/7253db7f-.../done/20261211193707-88da.json (sent 20:37:07, done 21:23:15
  when the Lead ran `mail read` after the owner asked in the Manager's chat).
- The Watcher (plugins/pc-kit/scripts/watch-servers.ps1) was not running: WATCH started pid 32288 at 19:40:53 local
  (WATCH-RESTART 0.1.68 -> 0.1.69, servers.log:7424-7425); its state files were last written 20:26:34-36 local, the last
  servers.log line is 20:23:26; no EXIT/HOLD/RESTART-SKIPPED line, nothing in Windows Application/System events. No
  restarter exists (it starts only at logon via start-servers.ps1). The Lead restarted it at 21:28 local
  (Win32_Process Create, detached; pid 29160).
- Talk detection is not the cause: session_mailbox.talk() returned False on the Lead transcript cut at every 10 min of
  the gap.
- A second layer: the Lead's skill only says it «may» read its mailbox (project-lead SKILL.md «Wake-up», «Mailbox:»).

## To do

1. Find why the Watcher exited (capture its stderr/exit: a crash log or a try/finally EXIT line; check how the 19:40
   self-restart spawns the new copy and whether that copy is tied to a parent process or job object).
2. An independent restarter: a dead Watcher (no process, or state files older than ~5 min) is started again and
   logged, without relying on the Watcher itself (e.g. a Windows scheduled task with a single-instance guard, or a check
   PC Service or the Lead's wake runs). Never start the Watcher as a child of a Claude session's shell.
3. Rule (owner approved the idea): during a talk with the owner the Lead runs `dev-kit-sessions mail read` in every
   turn that answers him, before writing the answer; silent work (a ГОТОВО merge) at once, a letter on the talk's topic
   goes into the answer, anything else for the owner to PROGRESS.md «Open questions». Place: project-lead SKILL.md
   «Mailbox:» paragraph, and docs/features/session-mailbox.md:33. A reviewer's exact wording is in the Lead's notes;
   write it via rules-kit:edit-rules.
4. Optional, decide: a Manager waiting on a mail letter's answer falls back to SendMessage after ~5 min.

Success: a killed Watcher comes back within a few minutes on its own, with a log line; the cause of today's exit is
named or a log now captures it; the rule is in the skill.

## Findings (Manager, 2026-12-11)

- The 19:40 copy (pid 32288) was started by the 0.1.68 copy (pid 10904) with Start-Process, so its ParentProcessId
  stayed 10904 after that copy exited. Stop-ProcessTree (a timed-out bounded run) picks children by ParentProcessId
  only: if a later child run got the reused pid 10904 and timed out, the Watcher counted itself as that run's child and
  killed itself, with no log line. Likely cause, not confirmed (no process-creation audit for 20:26); the fix makes it
  impossible and the restarter logs any other silent death.
- Fixes: true-descendant check (creation time) in the tree stop, shared with send-lib's sender stop (was taskkill /T);
  WATCH-EXIT log line on an unhandled error; detached starts (Win32_Process Create); ensure-watcher.ps1 run every
  5 min by a scheduled task that start-servers.ps1 registers (WATCH-REVIVED log line).
- To do 4 (Manager falls back to SendMessage): not done; with the restarter and the Lead's per-turn mail read the
  letter's wait is bounded by about 5 minutes. Decision left to the Lead if it still wants it.
- Live test 2026-12-11 22:01-22:02: the Watcher stopped by hand, ensure-watcher.ps1 brought it back with
  WATCH-REVIVED twice. The first live run found its own `-WatcherScript` argument as a "watcher" and did nothing; fixed
  (the script must be the `-File` target, own pid excluded). The guard task itself registers only at the next full
  start-servers.ps1 run (logon); not registered or run by the task yet.
- WATCH-EXIT trace (to do 1, part) not done: a try around the main loop would end the Watcher on errors it survives
  today; the guard's WATCH-REVIVED line marks any silent death instead.
- Spend: ~3% of the weekly limit, estimate; API: 0 USD.
