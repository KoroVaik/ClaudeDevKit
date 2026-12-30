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

Spend: none yet.
