# A program that grows after its start takes the PC's memory

The owner, passed by PC Service, 2026-12-30, 22:44: «Окей, тоді повертай з сесії до роботи всі, туши Unity і DevKit ліду напишеш про цю
ситуацію.» PC Service adds that he asked who let Unity take 8 GB. The same day, on the first such case: «чомусь не спрацював механізм, який
виділяє пам'ять. Коротше, треба буде теж розібратися.»

## The case (the Lead read `memory.log` and `daemon.log`, 2026-12-30)

- 20:51:57 the queue granted Unity of Prishch its memory, 20:52:07 it started. Its peak was 8117 MB; the project's figure is about 5.4-7 GB.
- 22:38:54 Claude closed 10 pinned sessions at once («low memory persists after shedding non-pinned», `~/.claude/daemon.log`).
- 22:41:34, only when the closed sessions waited to come back, the queue asked about Unity («чекає «L: Job»»); 22:43:04 the answer was «no» until
  23:15. PC Service then closed Unity by force on the owner's word.
- As PC Service reports, not checked: 16 `UnityShaderCompiler` processes took part in the growth, 1.1 GB was free, and session cd605696
  («Interaction: Розробка додавання точок») shows 25 kills and starts in `daemon.log`.
- By design today a start asks only once, and memory is freed only when somebody waits
  ([Share the PC's memory between projects](../docs/features/share-pc-memory-between-projects.md)). So nothing acts between a start and Claude's own closes.

## What he should get

Claude does not close his sessions because a program an agent started has grown. The script sees free memory running out in time and acts before Claude
does. The rules agreed on 2026-12-24 stay: a program in use is not closed without an answer, his own programs are never touched, unknown
counts as in use («в тупу тушити процес також поганий варіант»).

## To find out and decide (the Manager; a choice that changes what he gets or closes a program in use goes to the Lead)

- What Claude's own threshold is (`daemon.log`, `plugins/dev-kit/claude-facts.md`), and how fast the free memory fell that evening: is there time to act?
- What holds growth at the source: how many shader compilers Unity may run, the declared size of a program next to its real peak, a limit set by Windows.
  A change in Prishch itself goes to L: Prishch through the Lead.
- What the watcher may do at a low mark with no session waiting: lower idle programs, ask the session that uses the growing one, hold new starts.
- Whether the queue counts the shader compilers as part of Unity.
- Why cd605696 was started and killed so often, and whether that is a defect of ours.
- `pc/docs/known-issues.md` and `pc/scripts/memory-check.ps1` of MyLife (read only) say what else holds memory on this PC.

## Success criterion

- A replay of 20:51-22:44 on 2026-12-30, and of 16:07-16:20 the same day, shows when the script would have acted, what it would have done, and how much
  memory was free then; Claude's close does not come first.
- A test with a throwaway process that grows after its start: the script acts at the low mark, touches nothing in use without an answer, and
  the rules on the owner's own programs hold.

## Part 2: closed sessions come back too slowly

The owner, 2026-12-30, passed by the Lead: «Скажи Девкіт щоб передивився це раз на хвилину, бо якось все чересчур повільно.» PC Service explains:
after Unity closed at 22:44 over 8 GB were free, yet the sessions took over 5 minutes to come back.

- Cause (code and `servers.log`): the watcher brought back one session per round of a minute, whatever was free, and only from the second round down.
  22:43:33, 22:44:41 and 22:45:59 brought one lead each, the talks still waited at 22:45.
- Success criterion: when memory allows, every closed session that fits comes back in the same round; 1.5 GB stays free, the queue and its order
  stay, and a mass start does not repeat 16:07.

## Findings (2026-12-30, from the PC log, `daemon.log`, `memory.log`)

- Who grew: Unity itself held about 3 GB; its shader compilers took 2.5-4.3 GB more within 10-40 s, at 20:53, 21:19, 21:30 and 22:39. The queue does count
  them (the whole process tree: peak 8117 MB).
- Claude looks once a minute (at second 54) and closes below about 1024 MB. 22:38:33 had 3.2 GB free, the close came at 22:38:54: no time to ask anybody.
- cd605696: each pair of a kill and a start 5 s apart matches a custom compact (`servers.log`, MOVE at 22:37:24 beside the pair of that minute). The other pairs were not matched
  one by one. No sign of a defect.
- No documented Unity setting caps the compilers; reports on `-job-worker-count` contradict each other. The Lead passes this to L: Prishch himself.
- The Lead's yes, 2026-12-30: the guard (idle sessions, then the grown program, give back memory they do not touch; nothing closed) and freeing a program
  nobody uses after a low spell, with none of today's conditions loosened. He wants: a cheap look, a pause between trims, a log line with before, after and from whom;
  a test with a throwaway process on a shifted threshold; the live check in `BACKLOG.md`.

## Measured

- Throwaway process, the counter shifted to start at 3200 MB, +3.5 GB in 25 s and in 15 s: lowest free while it grew 1712 and 1664 MB, first trim at about 1.9-2.0 GB.
  When it then read all 3.5 GB back at once, free fell to 80-159 MB for a moment: the guard does not help a program that really uses all of it at once.
- The guard itself: 0.03 s of processor time in 18 s, 18 MB of its own memory.
- Replay (a model: idle sessions give 0.5-0.9 GB, Unity and its compilers part of theirs): in the evening no look of Claude falls under 1024 MB (lowest 1427-1827);
  16:02-16:21 lowest 1269, there also with the queue as it was then. The gain figures are assumptions, not measured on real sessions.

## State

- 2026-12-30, stopped at a safe point: the owner restarts the PC.
- Done on the branch `c/memory-growth`: part 2 (`watch-servers.ps1`; `test_watch_servers_heal.py` passed, 37 tests), the guard (`pc_memory.py`: `guard`, `keep_guard`,
  `free_some` after a low spell) with its tests, each run alone and passed.
- Left: the whole `test_pc_memory.py` and the other watcher tests; lint; docs (the feature, `start-leads-at-logon-and-heal-them.md` «one session per check», `plugins/pc-kit/README.md`,
  `docs/tech/map.md` if needed); `BACKLOG.md`: the live check of the guard with real Unity and sessions; a pc-kit version bump with its release mark; an independent review; merge main; `ГОТОВО` to the Lead.

Spend: not measured yet; API: 0 USD

## Part 2, more words of the owner (2026-12-30, passed by the Lead)

«А ти переказав, щоб зменшилась ця хвилина очікування хоча б до 20 секунд?», «Або взагалі прибрати ці очікування, бо я сенсу просто ніякого не бачу.»,
«Так зроби, щоб зараз уже стартанули всі сесії, якого хіра ждать.» Criterion: no pause between sessions; all closed ones that fit come back in one go, after a PC
restart too; only free memory (1.5 GB kept) may hold one, and it comes back within seconds once there is room. Handed in on its own, before the guard.

- The case after the restart: up at 22:57:42, watcher at 22:59:04, one talk back at 23:00:27, the next at 23:02:33, 8 left at 23:01 with 15.4 GB free. Causes: one a round, and two
  rounds down before the first. Bringing one session back takes about 1 s (`daemon.log`, 23:02:44-23:02:51), a lead 1-2 s.
- The 8 brought back by hand stood in the queue up to 5 minutes more and held places before others: now they leave it at the next look. The Watcher did not start them twice:
  it looks at the live process first.

## Part 3: sessions go on with cut work by themselves (after part 2, before the guard)

The owner, 2026-12-30, passed by the Lead: «Після таких хард-стопів, тобто там компер запускається чи клод тушить сесії, то вони не відновлюють самі свою роботу. Це
треба також пофіксати.»

- He gets: after a PC restart or a close on low memory every session with unfinished work goes on by itself. One that is done or waits on him makes no turn.
- First find in the records (22:38 and 22:57 today) who came back and stood, and why. Three cases: a turn cut in the middle; a turn that ended but waited on a helper or command
  that died; a session asked to stop before the restart.
- Limits: the full stop, the saving modes and a session he stopped stay stopped; no session starts Unity or another program of his against his word. Rule edits through
  `rules-kit:approver`. Loosening a limit: ask the Lead first.

## Part 4: two «PC Service» lines on the phone (after part 3)

The owner, 2026-12-30, passed by the Lead with a shot of the phone's list: «Чогось 2 сесії ПК-сервіс.»

- The Lead's check: after the restart at 22:57 the Remote Control server brought back the old conversation (7966c247, kept in `service-session.json`) and a second later an empty
  one (9b066a39, no transcript). `service_session.py tidy` takes only `empty` rows, which `hub-rules.py` writes when the old conversation takes the role over; here the role
  did not change, so no row. The Lead archived the empty one by hand.
- Wanted: after a server start the spare empty session leaves the list within minutes; never the kept one, never one the owner wrote in or just opened with «+». How to tell that
  one apart: find it in the records; if there is no sure way, write to the Lead. The Claude facts entry gets the find through `dev-kit:facts-keeper`: both may come up together.

## State of part 2 (2026-12-30, 23:30)

On the branch, not yet handed in. `test_watch_servers_heal.py` and `test_pc_memory.py` passed before the last small edit (`Test-JustTried`); `rules-kit:approver` said yes to the `hub.md` lines.
The review's points, all still to fix, then a test for each, and the heal and memory tests again:

1. Critical: `main()` of `pc_memory.py` returns 0 for a failed `return`, so the watcher counts it as granted and brings all back unchecked. Make a failed `return` exit non-zero (the watcher's plain check, one per round, stands in).
2. Critical: a scheduled session may be respawned twice in one round (`Invoke-TaskHeal`, then `Invoke-Schedule` on the same old `$agents`). Skip an id tried just now (`$taskHeals`, `Test-JustTried`).
3. `saving-lib.ps1:175-189` still brings back one per round: same `$memoryCounted` logic, a loop, the double-respawn guard too.
4. `Invoke-TaskHeal` skipped while `$starting` leaves `$liveSessions` empty, so `Invoke-LimitCheck` and `Invoke-SizeCheck` drop state: run it, skip only its respawn part.
5. A hung or long full start holds every other session back: bound it (say 30 s from the first round seen starting), then go on; log it.
6. `fits` counts returns nobody asks for any more: rounds without a pause up to 5 minutes. Check only ids refused in this round.
7. The 20 s guard is cut to 10 s by the second look: when the log names the job, keep asking `Test-SureClosed`.

Doubt to check on a throwaway session: whether `claude stop` drops the pid before the state reads `stopped` (then an old `spawned` line would count as surely closed).
Also left for part 2: `plugins/dev-kit/claude-facts.md` line 650 «brings back one per round» through `dev-kit:facts-keeper`; pc-kit version bump and release mark (main has 0.1.128); merge main; the partial `ГОТОВО`.
The guard is on the same branch (`keep_guard` in `cmd_serve`): part 2 goes in first, so take the guard's start out of that merge or hand it in switched off.
