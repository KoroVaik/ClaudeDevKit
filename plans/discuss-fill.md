# The fill notice of a «Discuss:» session goes to the session itself

Task «M: Сповіщення про заповнену розмову», 2026-12-18. From the defect in [the backlog](../BACKLOG.md) (retro finding
of Job, seen 2026-12-10).

## Now

When a «Discuss:» session passes the fill limit, the watcher sends the `fill:` event line to its Lead, which only passes
it on: a needless wake of the Lead and a needless message.

## Wanted

The watcher sends the notice to the overfull talk session itself, the way it sends `FILL self: ...` to a lead
(`plugins/pc-kit/scripts/watch-servers.ps1`, `Invoke-FillAsk`), once per session id, held while the owner talks in it,
worded for that session's own move (`continue-work-in-another-context save`, then
`dev-kit-sessions handoff save --session <its id> --file <file> --go`). The Lead gets no line for it.

The same holds for the other sessions the owner talks in («Design:», «Interaction:») if they take the same path; a
Manager's `fill:` line still goes to its Lead.

## Success criterion

A watcher test with an overfull «Discuss:» session in a lead's registry: the notice is queued to that session, none to
the Lead; with an overfull `M:` session the line still goes to the Lead. The rules that describe the old path
(project-lead SKILL.md, discuss.md, restarts.md, messages.md, the feature file) say the new one.

## Not in scope

The fill limit itself, how a move runs.

## Result

Done 2026-12-18: the watcher queues the notice to the talk session (`Invoke-TalkFillAsks`), holds it while the owner
talks there and marks it once taken; the Lead gets no line. A moved session that fills up again is told again
(`carry_keys` no longer carries the `fill` mark). Retro item: `Job/discuss-refresh-relayed-by-lead`.

Spend: ~0.4% of the weekly limit, estimate; API: 0 USD
