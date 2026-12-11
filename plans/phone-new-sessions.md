# Open new PC sessions from the phone

Status: started 2026-12-11 by the Lead.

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
