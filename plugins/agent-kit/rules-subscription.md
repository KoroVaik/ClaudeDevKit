# Rules subscription: agent-kit

Common agent rules for every project: the reply rules and message forms (`rules.md`, `values.json`), the session-start settings line and the generic hooks (Windows shell traps,
the scripts folder, no-op commands, variable rm, puzzled marks, word caps, long commands). `rules-kit` (the retro) reads this file; format:
`plugins/rules-kit/scripts/subscriptions.py`.

| Setting | Value |
|---|---|
| set | agent-kit |
| reviewed by | ClaudeDevKit |
| lands by | branch merged by L: ClaudeDevKit; bump plugins/agent-kit version with a release mark in plugins/agent-kit/releases.json |

## Files

| Path (glob, relative to the set root) | Type | Part kinds | Section |
|---|---|---|---|
| README.md | process | | |
| hooks/hooks.json | technical | hook agent-kit | |
| hooks/*.py | technical | hook agent-kit | |
| scripts/*.py | technical | | |
| values.json | talk | | |
| rules.md | talk | | |

## Signs

| Sign | Kind | Pattern |
|---|---|---|

## May change itself

| Path | Changes |
|---|---|
| README.md | word, sentence |
