# Discuss: new sessions on the PC from the phone

Status: discussion started 2026-12-11 by the Lead on the owner's ask.

## Owner's words (2026-12-11, Lead chat)

- Via PC Service: «Ну передавай, Ліду.» - «так» to «Передати L: ClaudeDevKit, щоб з телефона можна було відкривати
  нові сесії на ПК? (поряд із PC Service)».
- After the Lead asked him to open a new session through «PC New»: «Не зрозумів, що я тут перевіряю.»
- With two phone screenshots (plans/discuss-phone-sessions/1-korov-full.jpg: RosPC korov, «Запущено максимальну
  кількість сесій», PC Service; 2-env-picker.jpg: «Вибір середовища» with «RosPC MyRepositories 1 сесія» and «RosPC
  korov ⚠ 1 сесія»): «Чесно кажучи, взагалі не розумію, що за хрінь тут відбувається. Якісь 2 ПК, сервіси, в кожному
  є якась сесія. Що це за хрінь? Поясни мені нормально.»
- After the Lead explained the two entries: «Так а нащо мені 2 сесії?»
- After the Lead said PC Service holds one conversation and the second entry is for new sessions: «Запускай
  обговорення, бо ти якусь хрінь мені пропонуєш.»

- 2026-12-11, this session: «Так» to «Ти хочеш бачити на телефоні один вхід «мій ПК», а не два? (натиснув «+»,
  написав завдання, і воно пішло на ПК)». Accepted: one PC entry in the phone's environment picker.
- Asked why the server session cannot start sessions, then «Ну окей, так норм»; «Ні» to «так на перенесення PC
  Service у список сесій?»; «Так. Чим це погано?» to «прибираємо новий вхід «RosPC MyRepositories», а нові сесії
  просиш запустити саму PC Service? (як було до сьогодні)». Checked: PC Service rules already let it start a
  session for the owner (`plugins/pc-kit/rules/hub.md:72`, `start-session.ps1`).

## What is built now (merged 2026-12-11, plans/phone-new-sessions.md, pc-kit 0.1.67)

A second Remote Control server «PC New» runs next to PC Service, in the MyRepositories folder, up to 4 sessions,
same permission mode. The phone shows it as «RosPC MyRepositories»; PC Service shows as «RosPC korov».

## Open for the talk

What the owner actually wants from the phone (one entry or two, how PC Service and new sessions relate, what he
sees in the picker), and whether to keep, change or remove «PC New». Settled: see the last «Owner's approval».

## Rollback draft (superseded, reopened before the plan's «так»)

Decision: roll back «PC New». On the phone the PC keeps one entry, «RosPC korov» (PC Service), as before
2026-12-11. A new session on the PC is started by asking PC Service in words («запусти сесію в ...»); its rules
already allow that (`plugins/pc-kit/rules/hub.md:72`, `start-session.ps1`). Work in a project still goes to its Lead.
The phone's warning «Запущено максимальну кількість сесій» on «RosPC korov» stays; the owner accepted it (it only
says that entry holds one session, PC Service; it cannot be turned off).

Owner's words: «Так. Чим це погано?» to «прибираємо новий вхід «RosPC MyRepositories», а нові сесії просиш запустити
саму PC Service? (як було до сьогодні)»; «Тобто ролбек?» (answered: yes, the whole of today's change); «Ок» after the
warning was explained. This replaces his first «Так» to «one entry where «+» starts a new session»: he chose
the old way knowingly, so «+» on «RosPC korov» still opens nothing, and new sessions go through PC Service in words.
His «Ну окей, так норм» accepted only the explanation (he then said «Ні» to moving PC Service). The explicit yes is
his «так» to the short plan. No claude-facts entry names «PC New», so none to drop.

For the builders (revert of commit 93f867b, pc-kit 0.1.67):
- Remove the «PC New» row from `plugins/pc-kit/scripts/servers.psd1` and the `Spawn`/`Capacity` branch from
  `plugins/pc-kit/scripts/start-servers.ps1`; restore the `plugins/pc-kit/rules/hub.md:18` line («Only PC Service
  runs as a Remote Control server») and the PC New part of `docs/epics/run-all-projects-from-the-phone.md`.
- Bump pc-kit and add a release note in `plugins/pc-kit/releases.json`.
- After the merge, stop the running «PC New» server gracefully (`stop-servers.ps1`, never a kill), so the phone
  stops listing «RosPC MyRepositories»; the Watcher must not start it again.
- Mark `plans/phone-new-sessions.md` as rolled back with a pointer to this file.
- Check: after the stop, PC Service still answers from the phone and `servers.log` shows no HEAL for PC New.

## Reopened (2026-12-11)

Owner, after the rollback plan was shown: «Ти впевнений що не можна резим із кількома сесіями який продовжуватиме
розмову?»; «Так» to a live check on a throwaway entry.

Checked live 2026-12-11 (throwaway server «RC Test», folder under this worktree, removed): `claude remote-control
--name 'RC Test' --spawn same-dir --capacity 4`, stopped by Ctrl-C (the `stop-servers.ps1 -TargetPid` helper), then
started again with the same command: the same session came back (claude.ai session id and local sessionId unchanged,
«Capacity: 1/4»). Docs (code.claude.com/docs/en/remote-control): a plain re-run «brings back every session the server
was serving», about four hours after the stop, same window as `--continue`; not with `--no-create-session-in-dir`.
So one server can both open new sessions and keep PC Service after a restart; `--continue` is not needed.
Weak spot: a spawn server in the home folder starts every new session in the home folder, where the PC Service rules
load (`hub-rules.py` keys on cwd = home).

Owner, 2026-12-11: «А тепер ще раз обдумай ці всі підходи, нові дані і скажи, який самий правильний варіант рішення,
який покриє всі проблеми.» Session's verdict: one server «PC Service» in the home folder with `--spawn same-dir` and a
capacity, no `--continue`, plain restart; «PC New» removed. Weak spots told: new sessions start in the home folder;
brought-back old sessions take capacity places (the owner ends them with «Завершити»). Build notes: the PC Service
rules (`hub-rules.py`, cwd = home) must load only in PC Service's own session, not in spawned ones; the Watcher's
«of several home-folder sessions, the one the server started» pick must stay right; capacity well above 4.

Owner, 2026-12-11: «Давай так і зробимо. Нехай він закриває сесії, які не чіпались більше 3 днів.» (the Watcher
closes new sessions untouched for over 3 days). Checked live the same day (throwaway «RC Test»): `claude stop <id>`
refuses a server's session («No session matching»); killing the session's process frees its place (Capacity 1/4 ->
0/4, log «Session failed: Process exited with error») but the docs name no way to end or archive one session from the
PC, a killed session is served again when a device writes to it, and after a server restart the session came back
(only the pre-created one was tested). Docs: `--capacity` default is 32. So the session proposed: no auto-close; a
capacity of 32, so places do not run out (old sessions are gone anyway after the PC is off over ~4 h).

Owner, 2026-12-11, after «місця» were explained: «Ні, не треба. Я дуже рідко буду цим користуватися відкриванням
сесій через сесію сервера, бо це самі такі екстрені випадки, коли клод не запущений, а мені потрібно щось зробити на
комп'ютері через клод.» So: no auto-close, no 32; he closes the rare new sessions himself with «Завершити».

## Owner's approval (2026-12-11)

Agreed (the owner's «так» to the short plan confirms it):
- On the phone the PC has one entry, «RosPC korov». It holds PC Service as now, and «+» there opens a new session
  on the PC. «RosPC MyRepositories» («PC New») is removed. Use is rare: emergencies when no Claude session runs and
  something must be done on the PC.
- PC Service keeps its conversation after a server or PC restart as now (same ~4 h window as today's `--continue`);
  after the PC is off longer, PC Service starts a fresh conversation, as today (the owner was told).
- New sessions start in the home folder; the owner says in the first message where to work. He closes them himself
  with «Завершити»; no auto-close (none is possible from the PC: see «Reopened»).
- The «Запущено максимальну кількість сесій» warning goes away while places are free. Capacity stays 4 (the owner
  declined 32: «Ні, не треба», rare use); forgotten sessions can fill it, then he closes some with «Завершити».
- New sessions run in the same permission mode as PC Service, as «PC New» did.

For the builders:
- `plugins/pc-kit/scripts/servers.psd1`: the PC Service (Hub) row gets `Spawn = 'same-dir'`, `Capacity = 4`; the
  «PC New» row is removed. `start-servers.ps1`: the Hub starts as `claude remote-control --name 'PC Service'
  --permission-mode ... --spawn same-dir --capacity 4` with no `--continue` and no CONTINUE-FAILED fallback (a plain
  re-run brings the sessions back: claude-facts, «A `claude remote-control --spawn` server brings back its sessions
  when started again»). Keep the pre-created session (never `--no-create-session-in-dir`). When nothing came back
  (PC off over ~4 h), the server's fresh pre-created session is the new PC Service; log a line for it, as
  CONTINUE-FAILED did.
- PC Service rules (`hub-rules.py`, keyed on cwd = home) must load only in PC Service's own session (the server's
  pre-created session), not in sessions opened with «+»; find a reliable key and check it live. The Watcher's
  PC Service pick among several home-folder sessions (`watch-servers.ps1` ~2089-2106, `README.md` 107-108) and the
  PC Service rule lines on «PC New» (`rules/hub.md:5,18,64`) and the epic's server line are updated.
- Keep the epic and plugin README in step; bump pc-kit with a release note; mark `plans/phone-new-sessions.md` as
  replaced by this file.
- Check: from the phone, «RosPC korov» shows PC Service and «+» opens a new session; a «+» session comes back after
  a restart and «Завершити» frees its place (only the pre-created session was tested on 2026-12-11); a new session gets no PC
  Service rules; after a graceful server restart PC Service is the same conversation.

## Build (2026-12-11, M: one-phone-entry)

Built in pc-kit 0.1.69: PC Service row gets `Spawn`/`Capacity = 4`, «PC New» removed; `hub-rules.py` gives the rules only to the session kept in `~/.claude/pc-kit/service-session.json` (the server's oldest live session when the kept one is gone, log SERVICE-SESSION); Watcher and the title sync prefer that id. Checked live: a spawn server's pre-created session is a child `--session-id cse_<id>` process with the same flags a «+» session gets, so the key is the kept id, not a flag. Weak spot: if after a restart a «+» session comes back before the kept one, it takes over PC Service; the owner ends it with «Завершити». Phone check pending (via the Lead).

Spend: ~3% of the weekly limit, estimate; API: 0 USD
