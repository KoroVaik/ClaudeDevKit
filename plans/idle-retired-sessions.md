# Sessions that vanish after hours without action

Status: started 2026-12-16 by the Lead (defect, owner's ask via «L: Job»).

Owner's words (via L: Job, 2026-12-16): «і ще нехай дев кіт розбереться з цими відключеннями сесій, бо набридло»; addition: «ти перезапустив сесію і вона зникла з припинених», «я на проблему вказав!!!!», «НЕ потрапляють».

Facts from L: Job (not checked here): «Discuss: Технічна співбесіда Google» (Job, sessionId a12ce66f-f34b-4f9e-9894-9675f59f68e9, job e4c20c1f) waited on the owner mid-talk. ~/.claude/daemon.log: «bg retire e4c20c1f: idle-prompt, idle 8h» 2026-12-14T15:14:55Z, brought back 15:16:22Z; «bg retire e4c20c1f: settled, idle 8h» 2026-12-15T05:33:01Z, back 05:34:40Z; «bg retire e4c20c1f: settled, idle 8h» 2026-12-15T13:35:01Z, not brought back. Its Lead learned only at its own start. Who brought it back before and why not the third time: not checked. L: Job then archived the old session itself (dev-kit-sessions archive + claude rm e4c20c1f) after starting b34b4dea, so what the owner's stopped list showed before is not checked.

Problems:
1. A background session that waits on the owner (Discuss:, Interaction:, a Lead, a Manager) is retired by Claude after 8 h idle and is not always brought back; nobody tells the owner or its Lead.
2. A session Claude retired this way does not show in the Claude app's list of stopped sessions, so the owner cannot resume it himself.

Success criterion: find the cause of both from records (daemon.log, the watcher's logs and code, claude-facts.md); a session retired for idleness is either kept, brought back, or at least shown to the owner (stopped list or a line from its Lead) so he can resume it; the fix is checked on a real or test retire where it can be.
