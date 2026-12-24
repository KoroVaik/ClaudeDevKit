# Backlog

The one ordered queue of agreed tasks and defects: the top item is the next one. The project lead keeps the order by
«Поточна ціль» in [the product overview](docs/product.md); an agent adding an item puts it at the end. Raw ideas and
plugin change requests from other projects go to [IDEAS.md](IDEAS.md). Item format: see the Backlog item kind in
[the documentation standard](plugins/dev-kit/skills/documentation/SKILL.md).

- [ ] Check at the next week that reaches 98% of the weekly limit: the 2% left is enough for the owner's urgent requests.
  [Wind down at the weekly limit](docs/features/wind-down-at-weekly-limit.md)
- [ ] Check live: an owner-asked go on a busy session is force-moved within about 30-40 s and the new session gets
  the owner's later messages verbatim (tested only by replay, 2026-12-10).
  [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Check live (dev-kit 0.1.326, pc-kit 0.1.106 or later): a photo sent to a session that stands paused is known to its answer, and a paused Lead
  moves on a letter. Seen 2026-12-24: the owner's text gets the line about the compact at once, then its answer in the new chat
  ([plans/compact-waits-for-owner.md](plans/compact-waits-for-owner.md), «Status»). [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] Check live: the start hook itself starts a docs run after a code change and starts none in an unchanged project, and the
  next scope names 5 other old docs. [Tidy the docs once a week](docs/features/tidy-the-docs-once-a-week.md)
- [ ] Check the built-screen review at the next designed screen in Prishch (game shots, clips of moving states). It works on web screens: Zhratva,
  2026-12-17 and 2026-12-24. No Unity run only for this check (owner, 2026-12-24). [Design a screen](docs/features/design-a-screen.md)
- [ ] Check that a message sent on the owner's ask reaches a default-mode owner session and PC Service (not tested
  live). [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check the credit helper's sign-in cycle and resuming a finished helper by `SendMessage` (not tested live).
  [Log and reconcile API spend](docs/features/log-and-reconcile-api-spend.md)
- [ ] Check after a PC break of more than 4 hours: the owner writes in the old PC Service talk, it answers, the empty entry leaves the phone list, and an archived one does not come back (not tested live).
- [ ] Check a real PC reboot: the watcher brings the task sessions back (not tested live).
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Check a real limit stop: the stopped session goes on by itself after the reset (not tested live).
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Check live that a background session whose process died shows `(!?)` after 10 minutes, and its earlier mark again
  after it comes back. Waits for a real crash that nothing brings back: Claude restarted a killed throwaway session within seconds
  ([plans/backlog-checks.md](plans/backlog-checks.md), item 8). [Session titles show open questions](docs/features/session-titles-show-state.md)
- [ ] Check in Zhratva, from sessions started with dev-kit 0.1.329 and agent-kit 0.2.49 or later, that the time told for helper waits
  over a minute is within about 2 times of the real one ([plans/wait-estimates.md](plans/wait-estimates.md), «Check of 2026-12-24»); waits for about 20 such waits.
  [Run long commands in the background](docs/features/run-long-commands-in-the-background.md)
- [ ] Defect: a phone push came when the Lead started a Manager without `--remote-control` (seen once, 2026-12-05; four
  test sessions gave none, cause unknown). The owner reports it himself if it repeats: do not ask him.
  [Push fewer times](docs/features/fewer-pushes.md)
- [ ] Check live that a session changes its kind (Discuss to Design or back): the new chat picks up the talk and the old
  one ends with its link. [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check live from 2026-12-22 (pc-kit 0.1.98): read the ERROR-STOP, ERROR-PUSH and PUSH-DROPPED lines in `servers.log`; a real stop on a
  Claude error got one message, then at most one push ([plans/discuss-pc-service-compact.md](plans/discuss-pc-service-compact.md)).
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Check live after the next logon with pc-kit 0.1.101 or later: a lead brought back by `claude respawn` is seen in the
  phone app and runs no turn; if it is not seen, the return goes back to the old way.
  [Stop everything automatic](docs/features/stop-everything-automatic.md)
- [ ] Check live at the owner's next «вимкни все»: `dev-kit-autostart check` names no turn, ScheduleWakeup is held, and held
  messages show when the first turn after the stop is not the owner's.
  [Stop everything automatic](docs/features/stop-everything-automatic.md)
- [ ] Check live: a real benefit or rumour push reaches the phone through the Watcher (the first weekly one is due on Sunday 2026-12-27, 12:00),
  and one help center article does not bring several pushes the owner finds needless (Holiday 2026 would have brought 3-4).
  [Claude updates news](docs/features/claude-updates-news.md)
- [ ] Check what `claude respawn` does to a session that is listed without a pid but still runs (a scheduled wake brings
  such a session back). [Schedule wakes for project sessions](docs/features/scheduled-wakes.md)
- [ ] Check live: a session PC Service starts with `start-session.ps1` is pinned at once and still open after 8 h of waiting.
  [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Check live: the next weekly retro offer opens a report with the changes the offer named, not «Змін немає».
  [Fix agent problems in the retro](docs/features/fix-agent-problems-in-the-retro.md)
- [ ] Check live: after the owner's answer in words the title shows `>` at once; after a reply of only a launch line it stays `>`
  while the helper runs, then the number returns. [Session titles show open questions](docs/features/session-titles-show-state.md)
- [ ] Check live: a session Claude closed for low memory comes back through the Watcher that brings back started sessions, and one closed by
  `claude stop` and opened again is active in the app. [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Defect: `tools/release-number.py`, run during an uncommitted merge, wrongly renumbers plugins the branch did not touch (agent-kit and pc-kit,
  seen 2026-12-24 when main was merged into a branch). [Start leads at logon and heal them](docs/features/start-leads-at-logon-and-heal-them.md)
- [ ] Everything the owner must start by hand (a program, a game build, a script) sits in the scripts folder of `agent-kit.json`
  (`Desktop/Claude`): the file itself, or a `.lnk` with its working directory set when the file must stay where it is. The request
  names that folder and the file, never a deep path, e.g. «**Зроби:** відкрий ярлик `Prishch` - робочий стіл, папка `Claude`».
  The shortcut is removed after the user confirms the work with it is over, like scripts. Where: `plugins/agent-kit/rules.md`,
  «Questions to the user», the bullet «A console step for the user is never a command to type» (today only scripts and files
  picked in a dialog). Why: owner agreed 2026-12-24 («Так»); in Prishch he was sent to `Builds/two-physics` to start Prishch.exe:
  «Щоб я не шукав по комп'ютеру, де там цей файлик лежить. Тобто в даному випадку ти можеш просто ярлик туди якийсь помістити.»
  [Common rules for every project](docs/features/global-rules-plugin.md)
- [ ] Check live: in a running `bypassPermissions` session a quoted heredoc body is moved into a temporary file and the command runs.
  [Tech: hooks](docs/tech/hooks.md)
- [ ] Check live: a real Manager past a third of its context gets the Watcher's `FILL save` order, saves the handoff and sends its Lead the file name.
  [Catch wasted work](docs/features/catch-wasted-work.md)
- [ ] In a test with the owner (an «Interaction:» session) he only does what needs his hands and eyes and tells his impression.
  Everything the session can read itself (saved settings, logs, records, code) it reads itself and never asks him to press or read
  out. The brief a Manager or Lead writes for such a session holds no owner step of that kind; the session drops one it finds and
  does it itself. In a blind comparison the session tells which variant was which right after his verdict, and checks from the
  records that both were really played before it says so: he says «А повільніша», the session answers at once «А - це заміна
  ділянок». Where: dev-kit, the `project-lead` skill: «Start an «Interaction:» session» and the first prompt it writes
  (`SKILL.md`, `interaction.md`), and wherever its test steps are described. Why: owner agreed 2026-12-24 («Так»); in Prishch,
  «Interaction: Гра наосліп двома фізиками шкіри», the brief had him press «Показати назви» and read the names out, though the
  session could read them from the saved settings, and he could not find the button: «Подивись сам, нащо ти мене заставляєш це
  робити?», «Чому ти не міг просто додати А і Б, після чого я потестував би і ти сказав би, що є що?»
  [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
- [ ] Check live: the first time the queue itself closes a Unity nobody uses in Prishch (all saved, a letter to its Lead), and `prishch.py` ends with
  exit code 75 and opens no editor when memory is really short; agreed with the Lead first. [Share the PC's memory between projects](docs/features/share-pc-memory-between-projects.md)
- [ ] Check live (dev-kit 0.1.343 or later): a «Discuss:» session talks, builds through helpers, shows the result and closes in one chat; the Lead merges
  its parts and starts no Manager for them. L: Prishch reports on its own try. [Hand work to the project lead](docs/features/hand-work-to-the-project-lead.md)
