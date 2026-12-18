# Why the retry after a silent Lead turn rewrites the whole cache

Handed by the retro, 2026-12-18 (item dev-kit/wake-empty-turn-rewrite, file
`~/.claude/rules-kit/sets/dev-kit/items/wake-empty-turn-rewrite.md`).

Seen: L: Prishch (9514dbd1), transcript lines 712-721 and 807-812: a wake answered with thinking only, the host retried
and about 180k tokens were written twice. The cause of the cache miss is not checked.

## Do

1. Find from transcripts (read-only) whether the retry always rewrites the cache: several such turns in several leads, the
   cache read and cache write of the turn and of the retry, and what differs (age of the cache, a changed prefix, the
   removed thinking).
2. Write the checked cause as a Claude fact (`dev-kit:facts-keeper`), with a workaround when one exists.
3. A rule change only when the cause shows one that saves more than it costs; a forced tool call in a silent turn is out
   (it clashes with the rejected item p-noop-tool-calls). Any rule change of what the Lead does goes to the Lead as a
   question first.

## Success criterion

The cause is named with the transcript lines behind it, or the two best hypotheses with what would tell them apart.

## Result (2026-12-18)

**Cause.** After a thinking-only turn the host drops that answer and resends the same last user message with its nudge
("had no visible output") as a second text block. In doing so it adds one newline to the end of the original text, so
the text no longer matches the cache entry the turn wrote 1-2 s before. Model, parameters and earlier messages are the
same; the cache's age and removed thinking do not explain the miss on this entry.

Evidence (L: Prishch 9514dbd1, read / written tokens): L715 28114 / 181795, retry L720 30948 / 179005; L807 28114 /
193391, retry L812 30948 / 190601. The resent message is in L717 and L809, one character longer than L712 and L804.

All projects' main transcripts:

| Last block before the nudge | Retry hit the turn's entry | Missed |
|---|---|---|
| text, one newline added | 0 | 364 |
| tool result, nothing added | 441 | 156 (not explained) |
| nudge as its own message | 29 | 0 |

**When it is costly.** Only when the cache had expired before the wake. A warm retry reads the older entry and rewrites
only the last message; a cold one has no older entry and writes nearly everything again. 48 cold cases in 32 sessions
(2026-11-08 to 2026-12-18), 42 of them rewritten. So the retry does not always rewrite the whole cache.

**Not settled.** Three cold text cases with the added newline still read almost everything (9514dbd1 L986: 229989 / 405)
and one read part (8bba1c46 L53). Seven retries in chains of repeated nudges could not be compared and are not in the table. That the newline is
the cause is inferred from the byte difference and the counts; no live test was run.

**Rule change: none.** The host adds the newline, so nothing on our side stops the miss. Only visible text or a tool
call in the first answer avoids the retry: the first breaks the silent-turn rule, the second is the rejected
p-noop-tool-calls. The fact is in `plugins/dev-kit/claude-facts.md`.

Spend: <0.1% of the weekly limit, estimate; API: 0 USD
