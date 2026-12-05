# A new name for the Pult session

Status: talk done 2026-12-05, owner approved the plan; waits for a builder Manager, after the pult-cut merge.

Owner's words (2026-12-05, to the Lead): «Може дати назву сесії пульта іншу, типу PC_Server чи може ще щось порадиш», then «Давай обговорення».
Lead's proposal shown to him: rename the session «Pult» to «SOS» (the name in the phone's session list says it is for emergencies); weak spot: «Pult» appears in many rules and messages.

Context: plans/pult-names.md, «Owner's approval» (approved 2026-12-05): Pult is cut to the phone emergency entry, the watcher becomes Watcher, the plugin pult becomes pc-kit; that approval keeps the session name «Pult». A Manager «M: Пульт лише для аварій і нові назви» builds it now in .claude/worktrees/pult-cut.

Success criterion: the owner approves a session name (or keeps «Pult») and which places carry it (the phone session list, the push texts, the owner's global rules, the Lead skill); written in «Owner's approval» below, detailed enough for a Manager to rename with no further questions.

## Agreed in the talk (before the final yes)

- 2026-12-05: the name should read as a service entry to the PC, not an emergency one (owner: «Не аварійний а
  типу сервісний»); so «SOS» does not fit.
- 2026-12-05: the session's new name is «PC Service» (owner: «Так»; options shown: PC Service, PC Admin, Host,
  Ops, PC_Server). Places that carry the name today (an investigator's sweep, 2026-12-05): `servers.psd1:13` Session/Prefix; `start-servers.ps1:274` substring "already running"
  check (must match the exact `--name`, else a short name misfires); `watch-servers.ps1:1889,1902` and
  `hub.md:47` server-alive checks; push text `watch-servers.ps1:1626`; `status-page.py:97-99`; log parser
  `records/serverlog.py:43,54,60` (keep «Pult» as an old form); tests `test_records_sources.py`,
  `test_lead_rename.py:47`; text in hub.md, project-lead SKILL.md, claude-facts.md, the plugin README, ~45 other
  files, the owner's global CLAUDE.md line on the session.
- 2026-12-05: the name changes everywhere: the phone session list, pushes, rules, docs (owner: «Так. Від пульта не
  повинно лишитись нічого по ідеї»). Internal keys the owner never sees are renamed too.
- 2026-12-05: «Pult» stays only in old log lines and in finished plans (history is not rewritten); log parsers read
  both names for two weeks, then a cleanup drops «Pult», as agreed for the watcher (owner: «Так»).
- Checked: the name with a space is safe to pass: `start-servers.ps1:282-283` puts `--name` and the prefix in single
  quotes, and Leads already run under names with spaces («L: ClaudeDevKit»).
- Settled by the session from the owner's words (closing check, 2026-12-05): chat writes «PC Service» in Latin, as
  «Lead» and «Manager», never «Пульт» or «Сервіс»; this overrides pult-names.md «Owner's approval» item 1, last
  line (the session stays «Pult»); the build goes after the pult-cut merge, on `plugins/pc-kit` paths, its Lead
  restart folded into that one if timing allows; the plugin keeps the name `pc-kit` and its state folder; the
  running session is restarted under the new name by the builder after checking no session is busy.

## Owner's approval

Approved by the owner 2026-12-05 («Так» to the short plan in «Discuss: Нова назва сесії Pult»).

What the owner gets: the phone session for emergencies and service on the PC is named «PC Service» everywhere; no
«Pult» is left except in old logs and finished plans.

1. Order: build after the pult-cut Manager («M: Пульт лише для аварій і нові назви», plans/pult-names.md) is
   merged; all paths below are then under `plugins/pc-kit`. This approval overrides pult-names.md «Owner's
   approval» item 1, last line («The session stays named «Pult»»). If both builds can share one release, fold the
   Lead restart into one; else this build does its own.
2. The name: exactly `PC Service` (Latin, one space). `servers.psd1` entry: `Session = 'PC Service'; Prefix =
   'PC Service'`. In chat, rules and docs it is written «PC Service», in Ukrainian chat too, as «Lead» and
   «Manager»; never «Пульт», «Pult», «Сервіс» or «хаб» for the session. The plugin keeps the name `pc-kit` and its
   state folder `~/.claude/pc-kit/`: the plugin and the session are different things; say so in one line in the
   plugin README.
3. Code that keys on the name (line numbers as of 2026-12-05, before the pult-cut move):
   - `start-servers.ps1:274`: the «Already running» check matches a substring, case-insensitive; change it to
     match the exact `--name '<name>'` so «PC Service» cannot match other text.
   - `watch-servers.ps1:1889` (session named exactly `'Pult'`) and `:1902` (parent process `-match 'Pult'`), and
     `hub.md:47` (the server-alive check): the new name.
   - Push text `watch-servers.ps1:1626` «Pult не піднявся» -> «PC Service не піднявся»; every other pushed or
     owner-visible text that names the session.
   - `status-page.py:97-99`: home-folder sessions shown as «PC Service».
   - Internal keys the owner never sees are renamed too: the watcher's `'Pult'` target key and the wake-state key
     `PultNote|Pult` (keep reading the old state key once so no state is lost).
   - Log parser `records/serverlog.py:43,54,60` (`[LP]: \S+|Pult`, `HUB=("Pult","Пульт")`): add the new name, keep
     the old forms until 2026-12-19 (old logs), then a cleanup drops them; add that cleanup to PROGRESS.md next to
     the Watcher one. Tests: `test_records_sources.py`, `test_lead_rename.py:47`, and any test with the literal.
4. Text: every place that means the session (not the plugin, not the watcher): `hub.md`, `project-lead/SKILL.md`,
   `claude-facts.md`, the plugin README, `messages.md`, `manager/SKILL.md`, `hub-rules.py` docstring, docs/tech,
   docs/features, BACKLOG.md entries (e.g. «Pult: own remote client for agents» gets the new name), about 45 files
   in all (`rg -n "Pult|Пульт"`). Outside the repo, the builder edits the owner's global
   `C:/Users/korov/.claude/CLAUDE.md`: the two lines that name it («Pult's move of an idle session», «restarting
   Pult or its watcher»: the session becomes «PC Service», the watcher «Watcher»); `~/.claude/docs` has none.
   Finished plans keep «Pult» as history (pult-names.md counts once its build is merged).
5. Live switch: after the release the builder checks no session is busy (`claude agents --json`), stops the
   running «Pult» session and starts it under the new name (`start-servers.ps1`), then checks the phone session
   list shows «PC Service» (one live start also confirms the prefix with a space shows right).

## Build (M: Pult cut, same branch c/pult-cut, 2026-12-05)

Built with plans/pult-names.md in one release (one Lead restart). The Lead does the live steps after the merge.

Owner's global rules (local `C:/Users/korov/.claude/CLAUDE.md`, not in a repo; the Lead applies them and commits
in that folder's local git, reason: owner, 2026-12-05, «Discuss: Нова назва сесії Pult»):
- Line 200: «(a Lead's restart, Pult's
  move of an idle session)» -> «(a Lead's restart, the Watcher's
  move of an idle session)» (the move is done by the watcher, not by the session).
- Line 423: «(a PC reboot, restarting Pult or its watcher, stopping servers)» -> «(a PC reboot, restarting PC
  Service or the Watcher, stopping servers)».
`C:/Users/korov/.claude/docs` holds no «Pult» (checked 2026-12-05).
