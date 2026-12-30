# When a custom compact pays back

Measured 2026-12-30 from the store of records: the 279 moves of 2026-11-23 to 2026-12-30 (`log_events`, kinds `HANDOFF-CLEAR` and `MOVE`),
271 with both chats found. Asked by the owner's doubt that compacts come too early (about 200k tokens in the cache).

| Cache at the move | Context before | Moves | Paid back | Median calls to pay back |
|---|---|---|---|---|
| warm | under 150k | 18 | 11% | 56 (of the few that did) |
| warm | 150-200k | 47 | 80% | 24 |
| warm | 200-300k | 62 | 98% | 18 |
| warm | over 300k | 100 | 98% | 15 |
| cold (over an hour) | under 150k | 9 | 33% | 58 (of the few that did) |
| cold | 150-200k | 5 | 80% | 5 |
| cold | over 200k | 30 | 97% | 5 |

- Claim: over 200k a compact nearly always pays back; under 150k it mostly does not, since the fresh chat holds about 120k itself
  (median after the move) and lives on for a median of 88 calls (warm).
- How it was counted: units of [token weights](token-weights-and-weekly-limit.md) (cache read 0.1, write 1.25 or 2). Cost: the first 5 calls of
  the new chat without their output, plus the save of the notes. Gain: what the same calls would have cost with the old context,
  0.1 of the difference per call, 2 after a pause of over an hour.
- Weak spots: where the save could not be told from the load of older notes, the last 4 calls of the old chat stand for it. What was
  read again after the first 5 calls, or lost, is not counted, so the real gain is smaller. Whether the weekly limit weighs
  cache reads this way is not known.
