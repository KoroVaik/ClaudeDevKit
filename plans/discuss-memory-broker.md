# Sharing the PC's memory between the projects

Status: talk opened 2026-12-24.

Owner's words, 2026-12-24, in the Lead's chat:

> Отже, потрібно зробити автовідновлення сесій, це перше. І друге, треба сформувати якийсь механізм, який буде контролити, скільки
> кому пам'яті можна виділяти. Тобто проекти будуть запрошувати пам'ять, а механізм буде вирішувати, чи можна надати цю пам'ять, чи
> ні, чи почекати, чи попросити когось іншого зменшити навантаження. Тобто зробити це гнучким механізмом. Бо Unity іноді потрібна ця
> пам'ять, а іноді можна її почистити. І так само інші проекти можуть тримати пам'ять без потреби.

> Запусти дискашн стосовно цього.

The first point (sessions come back by themselves) is built by «M: Ідеї не гаснуть» (branch `c/bring-back-ideas`). This talk is about the second.

## Facts so far (checked by the Lead, 2026-12-24)

- Claude closes idle background sessions, pinned ones too, when free memory is low (daemon.log: 13 closes on 2026-12-24, in spells at
  02:25Z and 13:40Z). The floor is about 1024 MB by a public bug report, not verified; no documented setting changes it.
- The PC has 32 GB; 1.7-2.1 GB were free from 16:26 to 16:32.
- Largest holders at 16:26 (working set): Unity of Prishch 7.6 GB in 3 processes, two of them idle import workers with ~2.5 GB each;
  all `claude` processes 4.1 GB (one background session about 0.4-0.5 GB); chrome 1.8; WSL 1.3; a java process running since 12-21 1.2;
  dotnet 1.2 (Zhratva's API, worker and a design sandbox); Discord 0.7; the Prishch game 0.65.
- The 02:25Z spell began 45 s after the Unity editor started. What took the memory before 13:40Z is not known: the PC logger was broken
  (fixed in MyPC be0c8db, needs its restart).
- L: Prishch asks the owner in its own chat whether to set Unity's standby import workers from 2 to 0.
- No mechanism that shares memory exists in the plugins. The nearest: the shared-app lock with a queue (`dev-kit-app`), the Watcher's
  round every minute (`plugins/pc-kit/scripts/watch-servers.ps1`), messages between sessions (`plugins/dev-kit/messages.md`).

## Weak spots to weigh in the talk

- Windows gives memory without asking: the mechanism can only rule those who ask it (agents, scripts, leads), not the owner's own programs.
- A grant is a guess: Unity grows after its start. Real use must be measured, not only promised.
- Asking an agent to free memory costs a turn of the weekly limit; a ready script per project (what can be stopped, how) costs none.
- A program the owner uses right now must not be closed for an agent's request.
- The current goal is the same quality for less limit: the mechanism itself should run as a script.
- Whether a simpler step is enough: a rule per project for what stops when idle, plus a check of free memory before a heavy start.

## Checked in the talk (2026-12-24, 16:33 and later)

- The java process is the owner's Project Zomboid game server (1.2 GB, since 12-21), not a project's program.
- Unity's two import workers hold about 2.5 GB each since 03:26. Prishch's rule forbids agents to close the editor, and
  `uloop launch --quit` is a forced kill that loses unsaved work.
- Zhratva has one stop command (`tools/app.ps1 stop -By agent`) and an idle stop after 120 minutes, but both do nothing while the
  app is marked as the owner's; the main app and the design sandbox are both marked so now. A running worker job would fail on a stop.
- Job holds memory only during short crawls; it has a lock but no stop command.
- No project checks free memory before a heavy start.
- PC logger, 11-24 to 12-24: free memory below 2 GB in 0.5% of rows, 47 spells on 11 days. An undercount: about 210 of 737 hours
  have no rows. Claude closed sessions on low memory 63 times on 13 days since 11-14.
- In the top 3 holders while below 2 GB: claude 95% of rows (3.3 GB on average), chrome 53%, Unity 38% (4.5 GB), WSL 28%.
- To build on: the Watcher's round every 60 s; a free-memory check on the unmerged branch `c/bring-back-ideas` (for returning sessions
  only, 1536 MB); the PreToolUse hook `long-commands.py`, which can refuse a command with a reason. The app lock is per project, with
  no real queue. A message to a lead costs a model call plus the lead's turn.
- Hooks see only the agents' own commands, not the owner's starts and not a script's child processes.
- Session starts: any Lead runs `claude --bg` by its own rules; nothing counts sessions over the whole PC or checks memory first.
  One background session holds about 0.4 GB (process plus its host), so one idle Unity import worker equals about six sessions.
  At 16:45: 10 background sessions with a process, 5 of them idle, 2.0 GB free.

Owner, 2026-12-24 (idea under discussion, not yet a decision):

> Іноді треба запустити багато сесій і, відповідно, це може робити будь-який лід. Тобто треба якийсь централізований механізм, який
> буде аналізувати, кому скільки, які сесії варто запускати, виділяти пам'ять і так далі. Як думаєш?

## Owner's decisions

1. When memory is short, sessions where the owner himself talks start first; the rest wait in a queue. (2026-12-24: «Так.» to the question
   with this wording.)
2. A phone push says that some sessions wait because memory is short, and names possible ways to free it. (2026-12-24, his own words: «І має
   приходить пуш що деякі сесії чекають через нестачу памяті і вказувать можливі шляхи очищення».) Open: after how long a wait it comes.
3. Who sends that push: a live Lead whose prompt cache is still warm; when no Lead's cache is warm, `L: MyPC`. (2026-12-24, dictated:
   «А хоча ні. Тоді його доведеться будити в таких випадках. Хай краще шлете еліт, який зараз активний, щоб якого кеш не скиш. А якщо
   скиш і в усіх, то MyPK нехай шле»; replaces his earlier word that `L: MyPC` always sends it.) The Watcher decides and writes the text.
   How: warm = the transcript's last write is under about 50 minutes old (the Watcher already measures this for its idle move,
   `$MoveQuietMin`); among warm Leads an idle one before a busy one. No warm Lead and `L: MyPC` has no process: any live Lead, as the
   relay does now.
4. The push stays short; the chat of the Lead that sent it holds the detailed text with the problem. (2026-12-24, his own words: «А в тексті в
   сесії хай буде вже детальніша інфа з проблематикою».) How: the Watcher writes this text too, ready to copy, and the Lead posts it as it is
   beside the push call (today a relay writes nothing else: `pushes.md`, "Push request", changes for this kind). Content: which sessions
   wait and how long, how much memory is free and how much is needed, who holds the most, what the script already freed, what only the owner
   can close and how much each gives. Example shown to him 2026-12-24.
5. The central mechanism keeps a record of every heavy program an agent started: which project, what for. The owner's own programs (Chrome,
   Project Zomboid) are never closed by it, only named to him. (2026-12-24, his own words: «це дійсно ти не маєш права сам тушити. А от Unity
   ... запустив Claude, якийсь агент. І, відповідно, про це має бути запис у централізованому механізмі роботи з пам'яттю».)
6. All sessions being able to work matters more than Unity working faster: when memory is short, the project that started Unity lowers its load
   (one instance less, less in parallel), unless its Lead has a word that this work is critical and must be done as fast as possible; then
   it is told «cannot reduce for now» and the rest wait until it ends. («Бо пріоритетніше, щоб сесії всі працювали, аніж там в Unity
   пришвидшена була робота. Або ж ... лід Unity має вказівку, що це критично максимально швидко зробити ... Треба дочекатися і потім вже
   можна виділити пам'яті. Тобто має бути якийсь центр прийняття рішень по пам'яті».)
   Open: whether the script lowers it by a ready command, or asks that project's Lead each time (his words: «запит до ліда того проєкту»).

Checked 2026-12-24 about 17:20: this Unity was started by an agent's tool (`-ignorecompilererrors` is added only by `uloop launch`,
`unity-cli-loop/cli/dispatcher/internal/dispatcher/launch.go:317`). The same editor (pid 40456) now runs with no import workers, and free
memory rose from 2.0 to 6.1 GB: workers can go while the editor stays open. The text in point 4 names such spare parts under «звільнено», so its
example «зайвого не знайшлося» was wrong.
7. The push of point 2 comes only when a session has waited over 10 minutes. (2026-12-24: «Перше так».)
8. Who yields and whether anyone is asked (2026-12-24, his own words: «якщо лід проєкту, який зайняв пам'ять, спить, то дійсно можна це
   тушити ... Ну і також це може займатися інша child-сесія. Якщо вона в процесі, то варто в неї перепитати, чи можна потушити процес, бо в
   тупу тушити процес також поганий варіант»; replaces the advice to never ask):
   - no session of the project that holds the memory is working: the script lowers the load itself, with no question;
   - a session of that project is working (the Lead or a task session): the script asks that session whether it can be stopped;
   - it answers «no» or not at all: nothing is stopped, the others wait, and the push of point 7 names it.
   How: `claude agents --json` shows `busy` during a turn, a helper's run and a background shell (`plugins/dev-kit/claude-facts.md`, "A session
   with a background shell shows as busy"), so a running build or bake counts as work. A session belongs to a project by its folder.
   The «critical» mark of point 6 (with an end time) answers the ask in advance.
   Open: may the script close the whole editor. Today's rule forbids it (`plugins/unity-kit/skills/unity-editor/SKILL.md:55`, Prishch's
   `.claude/dev-kit.md`), since the owner works in the same editor; `prishch.py` opens a closed editor by itself (up to 20 minutes on a cold
   start). `uloop launch --quit` is a forced kill, so a save check and a clean exit are needed.
9. The script may close the whole Unity when nobody at all works with it and everything is saved, unless a record says it runs a critical
   long background process; then it is not touched. (2026-12-24: «Так, якщо ніхто взагалі не працює, то закривати можна. Звісно, якщо немає десь
   запису, що це фоновий процес критичний, який там має виконуватися довгий час».) Lifts the ban of `unity-editor/SKILL.md:55` and of
   Prishch's profile for this script only; agents still never close it themselves.
10. After a close the script leaves a letter in the mailbox of that project's Lead: which process was closed. («І коли закривається, то лишать
   запис в мейлбоксі ліда, що був закритий такий-то процес».)
11. He asked to think through how the Watcher, a Lead and a task session work together here, and to have a helper give its own view of it.

## Draft: how the Watcher, the Lead and a task session work together (not yet shown to the owner)

One PC-wide script `pc-memory` (pc-kit) with one state folder `~/.claude/pc-kit/memory/`; the Watcher's round (every 60 s) runs its decisions.
Only the Watcher grants, stops and writes; a session only asks, records and answers. No model call except the ask of a working session.

1. Declaration, in each project's `.claude/dev-kit.md`: its heavy programs, for each: the start command (a pattern), the usual size, a command
   that lowers it, a command that closes it safely (refuses with an exit code when something is unsaved or a job runs), a command that says
   «in use».
2. Start: a PreToolUse hook sees an agent's heavy start (`claude --bg`, `start-session.ps1`, a declared pattern) and asks `pc-memory request`. Enough
   free memory over the reserve: granted at once, recorded (project, session, program, size, time). Not enough: the hook denies the call
   with «in the queue, number N; the Watcher tells you when you may start». The agent goes on with other work or ends its turn.
3. Queue, each round: a granted request counts its declared size as used until the program has grown or 3 minutes passed. Order: sessions where the
   owner talks; sessions coming back after a close; the rest by time.
4. Freeing, only when somebody waits, from the cheapest: (a) spare parts nobody uses (idle import workers); (b) a program of a project with no busy
   session and no critical mark: lowered, then closed; (c) a program of a project with a busy session: that session is asked.
5. The ask: the Watcher sends the busy session that started it (else any busy one of that project) one message «can it be stopped? yes / no until HH:MM»; the
   session answers with a command `pc-memory answer yes|no --until`, not with a message. No answer in 10 minutes = no. A «no» holds until its time,
   and is not asked again before it.
6. Critical mark: `pc-memory critical --program unity --until HH:MM --why "..."`, set by the Lead or the session that runs the work; ends by itself.
7. After a stop: a letter in the Lead's mailbox (kind `ДО ВІДОМА`): what was closed, when, for whom, how to open it again. Delivered with the other letters, so it wakes
   nobody by itself. A session whose program is gone finds it on its next call: its start goes through point 2 again.
8. A wait over 10 minutes: the push and the detailed text (points 2-4, 7 of the decisions).
9. The Watcher is dead or the state is unreadable: the hook lets every start through (fail open).
