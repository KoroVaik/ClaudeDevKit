# Rules subscription: agent-kit

Common agent rules for every project: `rules.md` (given to agents at session and helper start, sections: How these
rules apply, Verify before you claim, Check before you act or agree, Answering, Reply style, Questions to the user,
The count line, Rule edits, News from helpers and sessions, Waits, Background commands, Helpers and models, Launch line, Stay in the
session's project, Machine hygiene, Git, Memory, Browsers, Windows tools, Plans, Process mistakes, Context compaction,
Scheduled runs, Message forms), its values (`values.json`), the on-demand docs in `docs/` (git, plans,
process-mistakes, browsers, windows-tools, costly-model-subagents), the session-start settings line and the generic
hooks (Windows shell traps, the scripts folder, no-op commands, variable rm, puzzled marks, word caps, the count line, long commands). `rules-kit` (the retro) reads this file; format:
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
| docs/*.md | process | | |

## Signs

| Sign | Kind | Pattern |
|---|---|---|

## May change itself

| Path | Changes |
|---|---|
| README.md | word, sentence |
