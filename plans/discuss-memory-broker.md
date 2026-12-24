# Sharing the PC's memory between the projects

Status: closed by the owner's «Так.» 2026-12-24; being built by «M: Спільна пам'ять ПК» on `c/pc-memory`: step 1 built, reviewed twice and checked with one live start; step 2 waits for Prishch's one-call close (section «Texts for the other projects»). Builders read «Owner's approval» first.

Spend: ~1% of the weekly limit, estimate; API: 0 USD.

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
   приходить пуш що деякі сесії чекають через нестачу памяті і вказувать можливі шляхи очищення».) After how long a wait: point 7.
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
   Whether anyone is asked first: point 8.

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
   Closing the whole editor: point 9. Today's rule forbids it (`plugins/unity-kit/skills/unity-editor/SKILL.md:55`, Prishch's
   `.claude/dev-kit.md`), since the owner works in the same editor; `prishch.py` opens a closed editor by itself (up to 20 minutes on a cold
   start). `uloop launch --quit` is a forced kill, so a save check and a clean exit are needed.
9. The script may close the whole Unity when nobody at all works with it and everything is saved, unless a record says it runs a critical
   long background process; then it is not touched. (2026-12-24: «Так, якщо ніхто взагалі не працює, то закривати можна. Звісно, якщо немає десь
   запису, що це фоновий процес критичний, який там має виконуватися довгий час».) Lifts the ban of `unity-editor/SKILL.md:55` and of
   Prishch's profile for this script only; agents still never close it themselves.
10. After a close the script leaves a letter in the mailbox of that project's Lead: which process was closed. («І коли закривається, то лишать
   запис в мейлбоксі ліда, що був закритий такий-то процес».)
11. He asked to think through how the Watcher, a Lead and a task session work together here, and to have a helper give its own view of it.

## How the Watcher, the Lead and a task session work together

Second version, after a helper's independent view (2026-12-24; the owner asked for it in point 11). The owner saw the outline of the first
version; the changes are technical. The free-memory check for returning sessions is merged into main (`watch-servers.ps1:1026-1038`).

One PC-wide script `pc-memory` (pc-kit), state in `~/.claude/pc-kit/memory/`, every change under one lock. The script itself grants, whoever
calls it, and writes the reservation before it frees the lock, so two starts at once cannot both pass. The Watcher's round only serves the
queue and frees memory. The only model turns are the ask of a working session and the push.

1. Where a start asks: inside the code that really starts something, not by a command pattern. Unity: `open_editor()` in Prishch's
   `Tools/agent/prishch.py:117-143`, just before `uloop launch` (any bridge call opens a closed editor, `:78-84`). Zhratva: `tools/app.ps1 start`. Sessions:
   `start-session.ps1`, the Lead's start of a session, and the Watcher's own returns and starts (`watch-servers.ps1:1194`, `:2926`, `:4616`). A move or restart of
   a running session carries its own memory over and never queues, or a Lead would stay down. A PreToolUse hook is only a net for a raw `claude --bg`.
2. Declaration by the project (its `.claude/dev-kit.md`): the program, its usual size, a command that lowers it, one that closes it safely, one that
   says «in use» without starting it (`prishch.py state` would reopen a closed editor, so not that one).
3. No memory: a session start is queued whole (name, folder, prompt file, model) and the script starts it later itself, so the Lead spends no
   turn on waiting. Unity: the wrapper ends with a «queued» exit code and the text «do not retry, you will get a message». A queued item has a
   deadline of 2 hours and is dropped when its requester is gone; a queued session start is not: it stays until it starts or its Lead cancels it, also when
   that Lead was closed meanwhile. A drop is told in a quiet letter to the Lead. Reservation: the usual size counts as used until the program has grown or 3 minutes passed.
   Order: sessions where the owner talks (`TALK_PREFIXES` in `session_titles.py:28`, and Leads), other sessions coming back, new sessions, then programs (point 6 of the
   decisions); by time inside each. A small start may pass a large one that does not fit yet.
4. Freeing, only when somebody waits, cheapest first: a program of a project where nobody works is lowered (Unity: its import workers), then closed;
   then the ask of a project where somebody works.
5. «Nobody works with it» means all of: no session of the project is in a turn or runs its command (`~/.claude/sessions/<pid>.json`: `busy` against
   `shell`; the script's own waiters do not count); the wrapper holds no «command running» mark; the owner has not used it lately (the PC logger already
   records the foreground program and idle seconds every 10 s); not in Play Mode, not compiling or importing; no critical mark. Anything unknown means «in use». A program with no start
   record (one he opened himself, or one from before the mechanism) counts as his: only named to him.
6. The ask goes to the working session that used the program last (a last-use stamp from the wrapper), not to the one that started it. It answers
   with `pc-memory answer yes|no --until HH:MM`. No answer in 10 minutes means no. A «no» is not asked again before its time.
7. Critical mark: `pc-memory critical --program <name> --until HH:MM --why "..."`, by the Lead or the session that runs the work; ends by itself.
8. Closing: the state `closing` is written under the lock, use is checked again, then the close. A start that meets `closing` queues behind the
   one the memory was freed for. The whole Unity closes only by one new bridge command that checks scenes, prefab and assets for unsaved work and exits in
   the same call; `uloop launch --quit` is a forced kill and is never used. Until that command exists the whole-Unity close stays off.
9. A letter follows every action that ended a process (a lowering and a stop of Zhratva's app too). It is «quiet»: it waits for the Lead's next turn (`lead-mail-inject.py` already shows letters then). A usual letter is due at once
   (`session_mailbox.py:382-386`) and would wake a sleeping Lead on a cold cache for each close.
10. The script fails or its state is unreadable: every start goes through (fail open). The Watcher dies: `ensure-watcher.ps1` revives it within 5 minutes and the
    queue goes on from the file.

The cited places were read again by this session on 2026-12-24 (`prishch.py:78-84`, `launch.go:198-207`, `ScenarioTool.cs:95-101`,
`watch-servers.ps1:1026-1038`, `session_mailbox.py:382-386`, the `busy` and `shell` fact in `claude-facts.md`).

## Owner's approval

What he gets, each point from his own words above («Owner's decisions», by number):

1. One central mechanism on the PC decides about memory. Every heavy start by an agent (a session of any Lead, Unity, Zhratva's app) goes
   through it: enough memory, it starts; not enough, it waits in a queue. A queued session is started by the script itself (5, 6, 11).
2. First in the queue: sessions where he talks. The rest wait (1).
3. The mechanism records each heavy program an agent started: project, session, what for. His own programs (Chrome, games, Discord) are never
   stopped, only named to him (5).
4. All sessions being able to work matters more than Unity's speed: Unity lowers its load when somebody waits, unless the work is marked
   critical; the mark has an end time (6).
5. Nobody works in the project that holds the memory: the script frees it with no question. A session works there: it is asked first; «no» or
   silence for 10 minutes means nothing is stopped (8).
6. The whole Unity may be closed when nobody works with it, he has not used it lately himself, all is saved and no critical process is recorded (9).
7. After a close, a letter in that project's Lead's mailbox names what was closed; it waits for the Lead's next turn (10).
8. A session has waited over 10 minutes: a short push, and the detailed text in the chat of the Lead that sent it. The sender: a Lead with a warm
   cache, else `L: MyPC` (2, 3, 4, 7). No such push from 23 to 8 (the Watcher's
   existing rule for queued pushes; told to him, he said nothing on it). One push per shortage: a new one only after the queue has been empty.

Two steps (owner, 2026-12-24: «Так.» to «Спершу зробити чергу, пуш і зменшення навантаження Unity, а закриття всієї Unity - другим кроком? (питання до сесій
теж другим)»):

- Step 1: `pc-memory` with its lock, records, reservations and queue; all start places go through it; lowering a program of a project where nobody
  works (Unity's import workers), with the critical mark; the letter; the push and the detailed text. While a session of that project works,
  its program is left alone.
  Zhratva's app: `app.ps1 stop -By agent` when nobody works in Zhratva and no worker job runs; marked as the owner's, it is only named to him.
- Step 2: the ask of a working session (`pc-memory answer`), the safe one-call close in Prishch's Unity bridge, then the close of the whole Unity and the
  change of the ban in `unity-editor/SKILL.md:55` and Prishch's profile. It follows step 1 with no new yes needed.

Session's choices, not his words, named in the closing plan: 10 minutes for a session's answer, 30 minutes for «lately».

For the builders: the section above («How the Watcher, the Lead and a task session work together») is the design. The memory kept free after
a start is the Watcher's `$MinFreeMB` (1536); a session counts as 400 MB, Unity as 3000 MB, corrected from the records of real use. «Lately» for the
owner in Unity: Unity was in front with input within the last 30 minutes. Changes in Prishch and Zhratva are made by those projects' own sessions, by a
`ДОРУЧЕННЯ` through the Leads. The feature file `docs/features/share-pc-memory-between-projects.md` is written by the builder with step 1: the
documentation standard keeps unbuilt behaviour out of feature files.

Success of step 1: with little memory free (a test value of `$MinFreeMB`), three session starts at once give one start and two in the queue; they start by
themselves when memory frees up; after 10 minutes one push comes with the named programs; no session of a busy project loses a program.

Found by the closing check, 2026-12-24: L: Prishch set Unity's standby import workers to 0 that day at 16:59 (`UserSettings/EditorUserSettings.asset:38`), with
the owner's yes in its chat. So the 4 GB are already free without this mechanism, and lowering Unity in step 1 frees little; real freeing of Unity comes with
step 2. The order of the steps is the builders' choice (owner, 2026-12-24: «Яка мені різниця? Якими частинами ти це робитимеш? Мені головне результат»): it
stays as above, one task from start to end, done only when both steps work.

## Texts for the other projects (sent through the Lead)

Common to both. Call the script by its full path: `python -X utf8 C:/Users/korov/MyRepositories/ClaudeDevKit/plugins/pc-kit/scripts/pc_memory.py <command>`, with the working folder inside the
checkout. Its exit code 75 means «wait»; every other code, a missing file or a time-out (allow 20 s) means «go on». On 75 print its output and end the
command with exit code 75, no retry. Fields: `docs/tech/project-profile.md` of ClaudeDevKit, `## memory`.

### Prishch

1. `Tools/agent/prishch.py`, `open_editor()`: right before `uloop launch`, after the worktree check, call `program --program Unity --pid <os.getpid()>
   --why "<the prishch.py command line, short>"`.
2. `uloop()`: once per process, before its first bridge call, call `use --program Unity --pid <os.getpid()>`. The mark «a command runs» lives as long as this pid.
3. A new command `prishch.py memory-in-use`. It never opens a closed editor (`uloop_once`, not `uloop`) and does not call `use`. Exit 0: no editor, or the editor is
   in Edit Mode and neither compiles nor imports. Exit 3 with one line why: Play Mode, compiling, importing, a build, or no answer in 40 s.
4. A new command `prishch.py memory-lower`: takes down Unity's idle import workers in the open editor with no restart, if the Unity API allows it (check
   `AssetDatabase.DesiredWorkerCount` and `ForceToDesiredWorkerCount` in the docs of the version in use). Exit 0 done, 3 not now or none to take down. If there is
   no safe way, leave `-` in the table: standby workers are 0 since 2026-12-24.
5. A new bridge command and `prishch.py memory-close` on it. In ONE call, on the editor's main thread: refuse when in Play Mode, compiling, importing or building; refuse when
   any open scene is dirty, a prefab stage is open with changes, or any loaded asset is dirty and unsaved; else `EditorApplication.Exit(0)`. It saves nothing itself
   and shows no dialog. Exit 0: it exits (wait up to 90 s until the process is gone); 3 with the reason: refused. Never `uloop launch --quit`, never a kill.
   Test: a dirty scene, a dirty material and an open changed prefab each refuse, a clean editor exits; on a test project or with the owner's yes for his editor.
6. `.claude/dev-kit.md`, a new section:

       ## memory

       | Program | Size MB | Processes | In use | Lower | Close |
       |---|---|---|---|---|---|
       | Unity | 3000 | Unity.exe | `python -I -X utf8 Tools/agent/prishch.py memory-in-use` | `python -I -X utf8 Tools/agent/prishch.py memory-lower` | `-` |

   In Close put `python -I -X utf8 Tools/agent/prishch.py memory-close` only after point 5 passed its test.
7. The ban in `.claude/dev-kit.md` (`## unity-editor`, «the editor is never restarted, closed or killed») gets, together with that Close cell: «Exception: the
   script `pc-memory` closes it with `prishch.py memory-close` when nobody works with it and all is saved; agents still never close it.»
8. Long work that must not be disturbed: `python -X utf8 C:/Users/korov/MyRepositories/ClaudeDevKit/plugins/pc-kit/scripts/pc_memory.py critical --program Unity --until HH:MM --why "..."` (`--off` ends it). Only on the owner's word that the work is critical.

### Zhratva

1. `tools/app.ps1 start`: when the owner of the record will be `agent` and the API or the worker is not running, right before `docker.ps1 start`, call `program --program App
   --pid $PID --why "<session or branch>"`. On 75: write no `App.json` (move the call before `Write-AppRecord`, or undo it), print the output, exit 75. An owner's start never asks.
2. `tools/dev.ps1 restart` by an agent, while the app's record says `agent`: call `use --program App --pid $PID`.
3. A new action `app.ps1 memory-in-use`. Exit 3 with one line why when: `App.json` is missing or says `owner`; `Get-RunningJobCount` is above 0, or is -1 while the worker listens;
   the last interaction (`Get-LastInteraction`) is under 30 minutes old. Else exit 0. It starts nothing.
4. A new action `app.ps1 memory-close`: runs the check of point 3 again, then the same as `stop -By agent`. Exit 0 only when the app was really stopped, 3 with the reason when
   not (today `stop -By agent` exits 0 also when it stops nothing).
5. `.claude/dev-kit.md`, a new section (check the process names on a running app; each must have the checkout's folder in its path or command line):

       ## memory

       | Program | Size MB | Processes | In use | Lower | Close |
       |---|---|---|---|---|---|
       | App | 1200 | dotnet.exe, Zhratva.Api.exe, Zhratva.Worker.exe, node.exe | `powershell -NoProfile -File tools/app.ps1 memory-in-use` | `-` | `powershell -NoProfile -File tools/app.ps1 memory-close` |

6. Check in a worktree: an agent start is recorded (`pc-memory status`), `memory-close` stops it, an app of the owner is refused with 3.
