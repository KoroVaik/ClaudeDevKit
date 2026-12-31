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

## Why some sessions compact too often, and the limit that costs least

Measured 2026-12-31 from the transcripts of 96 moves of 2026-11-07 to 2026-12-31 whose old and new chat were both found (a move is matched by its handoff
file's name). Asked by the owner's remark that «Interaction: Розробка додавання точок» compacts too often.

| Chats after a move | n | At the start | First reply | Work read in, share of the growth | Of the work read: word for word in the old chat too |
|---|---|---|---|---|---|
| all | 96 | 79k | 132k | 37% (rules 14%, handoff 6%, own output 26%, messages and hooks 11%) | 29% |
| Leads | 26 | 104k | 144k | 27% (rules 28%) | 21% |
| Managers | 13 | 70k | 137k | 48% | 31% |
| that session | 15 | 75k | 137k (last three: 219-296k) | 49-50% | 29% |

- Cause: the session itself reads code, plans and logs, mostly in its first 40 calls. About 70% of what it reads the old chat had not read, so it is new
  reading, not repeats. Of the repeats a half to two thirds is in files the new chat does not edit: about 15 thousand tokens a chat in that session,
  the most a better handoff could spare. Code copied into the handoff would fill the context just the same.
- The size at which a compact costs least depends on what the reload costs. Model, per chat: 0.1 of the context per call, plus the reload (the first 10, 20 or 30 calls beyond
  their cache reads, and 60 thousand units for the save) spread over the calls until the limit, with the chat's own growth per call. Cost against today's 33%, and the calls between two compacts:

| Chats | 33% | 40% | 45% | 50% |
|---|---|---|---|---|
| over 200k after 20 calls (21) | 1.00, 40 calls | 0.88, 69 | 0.88, 87 | 0.91, 112 |
| the same without that session (12) | 1.00, 46 | 0.96, 79 | 0.98, 103 | 1.02, 125 |
| that session (14) | 1.00, 37 | 0.86, 60 | 0.86, 76 | 0.88, 91 |
| under 200k after 20 calls (56) | 1.00, 81 | 1.05, 120 | 1.11, 146 | 1.18, 172 |

- Claim: 33% is right for most sessions; for one that holds over 200k after its first 20 calls, 45% costs no more and gives about twice the calls between compacts.
  With the reload taken as 10 or 30 calls the first row at 45% reads 0.96 and 0.82, the last 1.15 and 1.10: the order holds.
- Decided 2026-12-31: 40% for such chats, as a trial: the same cost, and less of what is not measured. The check stands in [the backlog](../../BACKLOG.md).
- Weak spots: a model, not a trial; growth beyond 33% is taken as before it; the units are the weights above; whether a session works worse with
  450 thousand tokens in view is not measured; a wake after the cache expired costs more in a larger context.

## A talk that waits only for its end

Measured 2026-12-31 from the transcripts since 2026-11-07: 117 times a talk asked the owner only whether it ends («Це все, що хотів обговорити?», «Закриваємо?»).

| What | Figure |
|---|---|
| Answered within 50 minutes | 107 |
| Not answered by then | 10 (at least 3 answered later in the same chat, 4 moved) |
| A late yes on a cold cache, no compact | about twice the context: 419 thousand units at 222 thousand tokens, some 700 at 346 |
| A pause and the yes in the new chat | 129 thousand units for the notes, about 184 for the first 8 calls: 313 together |

- Claim: a compact at the fill limit is wasted on such a talk, since the yes mostly comes soon and on a warm cache. A pause at 50 minutes
  pays above some 160 thousand tokens when the yes does come later. A talk already closed waits for no answer, so neither pays there.
- Decided 2026-12-31: no compact at the limit for a talk that asked for its end or is closed; at 50 minutes only the closed one is left alone.
- Weak spots: 10 late cases are few; when no answer ever comes, the pause is a loss of its 129 thousand units.
