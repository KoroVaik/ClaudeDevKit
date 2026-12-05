# Rules subscription: pc-kit

PC Service for the owner's phone: its rules (added to the home folder by the SessionStart hook), the status page and the
scripts that start, watch and restart the servers and the leads. `rules-kit` (the retro) reads this file; format:
`plugins/rules-kit/scripts/subscriptions.py`.

| Setting | Value |
|---|---|
| set | pc-kit |
| reviewed by | ClaudeDevKit |
| lands by | branch merged by L: ClaudeDevKit; bump plugins/pc-kit version with a release mark in plugins/pc-kit/releases.json |

## Files

| Path (glob, relative to the set root) | Type | Part kinds | Section |
|---|---|---|---|
| rules/hub.md | talk | hook pc-kit | Answering "статус" |
| rules/hub.md | talk | hook pc-kit | Phone push |
| rules/hub.md | process | hook pc-kit | |
| README.md | process | | |
| hooks/hooks.json | technical | hook pc-kit | |
| hooks/*.py | technical | hook pc-kit | |
| scripts/*.ps1 | technical | | |
| scripts/*.psd1 | technical | | |
| scripts/*.py | technical | | |

## Signs

| Sign | Kind | Pattern |
|---|---|---|
| a lead or a server restarted outside the scripts | process | a Bash or PowerShell call that stops or starts a lead or a PC Service server (`Stop-Process`, `taskkill`, `claude stop`, `claude --bg`) and does not run a script of `plugins/pc-kit/scripts` |

## May change itself

| Path | Changes |
|---|---|
| rules/** | word, sentence, new sign |
| README.md | word, sentence |
