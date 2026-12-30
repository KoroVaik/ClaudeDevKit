# No automatic compact under 150k tokens

Owner, 2026-12-30: «1 так» to «з 27 кастомних компактів до 150 тисяч токенів окупились 5, а від 200 тисяч - майже всі. Не робити автоматичного компакту до 150 тисяч?». His first
words, 2026-12-27: «в мене є підозра, що ми надто рано часто робимо компакт».
The measurement: [custom-compact-payback.md](../docs/findings/custom-compact-payback.md).

## What to build

- No custom compact starts by itself, and no session is asked for one, while its context holds under 150k tokens: the idle move ask first of all
  (`$MoveQuietMin`, `$MoveGrowTokens` in `plugins/pc-kit/scripts/watch-servers.ps1`), and any other automatic trigger found. One value, in one place.
- What stays: a compact the owner or a lead asks for; a clean release; the fill limit (0.33 of the window) as it is (a small window, where 0.33 is under
  150k: the Manager decides by the numbers and says so).
- The compact before a session is closed at the switch to the super saving mode has his own word of 2026-12-30 («зробити компакти для всіх сесій, які будуть фактично вимкнені»;
  plans/economy-modes.md, "Compacts at the switch"): leave it as it is, and say in the hand-in what it would save with the floor.
- An idle session under the floor goes cold with no ask and no pause line.

## Success criterion

- A test: a session of 140k that grew by 60k and is idle for 50 minutes gets no ask; one of 160k gets it.
- The docs that describe the idle move and the skill texts (`restarts.md`, "Move ask") name the floor.

## State

Built: `$MoveMinTokens` = 150000 in `plugins/pc-kit/scripts/watch-servers.ps1`, checked by `Get-MoveSizeWhy` for both idle asks (a lead; a task or scheduled
session). The records name the skip `under_floor`. The saving mode closes a resting session under the floor without waiting for an ask that will not come.

- Fill limit: left at 0.33 of the window. All models that ran sessions in December have a 1M window by the table in `sessions.py`, so it means 330k. Only on a 200k
  window would it ask at 66k; no such session is in the records.
- Compacts at the switch to the super saving mode: left as they are. With the floor each session under 150k would save about one turn that writes its notes,
  roughly 0.01% of the weekly limit (reckoned from token weights, not measured: no such compact is in the records yet).

Spend: <0.1% of the weekly limit, estimate; API: 0 USD.
