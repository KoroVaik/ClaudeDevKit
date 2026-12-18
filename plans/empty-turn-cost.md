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
