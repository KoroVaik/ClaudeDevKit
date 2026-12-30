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

## State

- 2026-12-30: handed to a Manager.
