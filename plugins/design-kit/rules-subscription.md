# Rules subscription: design-kit

A UI/UX designer for any session: one skill and two agents. `rules-kit` (the retro) reads this file; format:
`plugins/rules-kit/scripts/subscriptions.py`.

| Setting | Value |
|---|---|
| set | design-kit |
| reviewed by | ClaudeDevKit |
| lands by | branch merged by L: ClaudeDevKit; bump plugins/design-kit version with a release mark in plugins/design-kit/releases.json |

## Files

| Path (glob, relative to the set root) | Type | Part kinds | Section |
|---|---|---|---|
| skills/design-page/SKILL.md | process | skill design-kit:design-page | |
| agents/page-drawer.md | process | agent design-kit:page-drawer | |
| agents/page-judge.md | process | agent design-kit:page-judge | |
| slots.md | process | | |

## Signs

| Sign | Kind | Pattern |
|---|---|---|
| the owner finds an obvious flaw on a shown page | process | after a picture sent in a design-kit:design-page part, the owner's message names cut text, a strange word, doubled content or a stretched block |

## May change itself

| Path | Changes |
|---|---|
| skills/** | word, sentence, new sign |
| agents/** | word, sentence, new sign |
