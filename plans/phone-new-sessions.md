# Open new PC sessions from the phone

Status: replaced 2026-12-11 by plans/discuss-phone-sessions.md («PC New» removed; PC Service opens new sessions).

## Owner's words

Passed by PC Service, 2026-12-11: «Ну передавай, Ліду.» - his «так» to PC Service's question «Передати L: ClaudeDevKit,
щоб з телефона можна було відкривати нові сесії на ПК? (поряд із PC Service)».

## Fact from PC Service (checked 2026-12-11)

In Claude on the phone the device RosPC shows «Запущено максимальну кількість сесій»; the list has only PC Service.
The server runs as `claude remote-control --continue --name "PC Service" ...` without `--spawn`/`--capacity`
(claude-facts: «--continue cannot be combined with --spawn»), so it holds one session and no new one can be opened
from the phone on the PC.

## Task

Make it possible to start a new session on the PC from the Claude phone app, while PC Service keeps running as
now (its `--continue` stays). Likely a second Remote Control server with `--spawn`/`--capacity`, started and healed
like the others; check in the Claude Code docs and on this PC which folder new sessions start in and in which
permission mode, and that the phone shows both. Record new checked app behaviour through the facts-keeper.
Anything that changes what the owner sees beyond «I can start a new session from the phone» goes to the Lead
as a question first. A test with the owner's phone goes through the Lead («Interaction:» session).

## Success criterion

From the phone the owner starts a new session on RosPC; PC Service still works; the server comes back after a
PC restart.

## Design (Manager, 2026-12-11)

Survey of pc-kit scripts: a second non-lead row in `plugins/pc-kit/scripts/servers.psd1` is started, healed by the
watcher and stopped like any server; `start-servers.ps1` needs a branch for `Spawn`/`Capacity` (skip `--continue`).
It must not run in the home folder: `--continue` of PC Service and the hub rules (`rules/hub.md:5`) key on that folder.
Proposal sent to the Lead: row «PC New», folder `MyRepositories`, `--spawn same-dir`, `--capacity 4`,
`--permission-mode bypassPermissions` as the other servers. Open: how the phone lists two servers of one PC (live check).

## Result (2026-12-11)

Lead's yes. Built: row «PC New» in `servers.psd1`, spawn branch in `start-servers.ps1`, hub rule and epic line,
pc-kit 0.1.67. Checked: lint and unit tests pass; started from this worktree, `PC New` runs with
`--spawn same-dir --capacity 4` beside PC Service (`--continue` unchanged). Not checked: the phone listing and
opening a session (the Lead's phone test), heal after restart (the watcher reads the installed plugin, so after merge).
Spend: ~1% of the weekly limit, estimate; API: 0 USD
