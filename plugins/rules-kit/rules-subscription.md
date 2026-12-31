# Rules subscription: rules-kit

The rules plugin: the retro, the edit-rules skill, its checker agents, the templates and the scripts and hooks that
serve them. It subscribes itself, reviewed by ClaudeDevKit. Format:
`plugins/rules-kit/scripts/subscriptions.py`.

| Setting | Value |
|---|---|
| set | rules-kit |
| reviewed by | ClaudeDevKit |
| lands by | branch merged by L: ClaudeDevKit; bump plugins/rules-kit version with a release mark in plugins/rules-kit/releases.json |

## Files

| Path (glob, relative to the set root) | Type | Part kinds | Section |
|---|---|---|---|
| skills/retro/SKILL.md | process | skill rules-kit:retro | |
| skills/edit-rules/SKILL.md | process | skill rules-kit:edit-rules | |
| skills/useful-practice/SKILL.md | process | skill rules-kit:useful-practice | |
| agents/rule-reviewer.md | process | agent rules-kit:rule-reviewer | |
| agents/part-reader.md | process | agent rules-kit:part-reader | |
| agents/talk-reader.md | process | agent rules-kit:talk-reader | |
| agents/message-reader.md | process | agent rules-kit:message-reader | |
| agents/approver.md | process | agent rules-kit:approver | |
| agents/replayer.md | process | agent rules-kit:replayer | |
| templates/global-rules-subscription.md | process | skill rules-kit:retro | |
| templates/cause-matcher.md | process | skill rules-kit:retro | |
| templates/practice-*.md | process | skill rules-kit:useful-practice | |
| slots.md | process | | |
| hooks/hooks.json | technical | hook rules-kit | |
| hooks/*.py | technical | hook rules-kit | |
| scripts/retro.py | technical | skill rules-kit:retro, hook rules-kit | |
| scripts/retro_*.py | technical | skill rules-kit:retro, hook rules-kit | |
| scripts/subscriptions.py | technical | skill rules-kit:retro, hook rules-kit | |
| scripts/*.py | technical | | |
| bin/* | technical | | |

## Signs

| Sign | Kind | Pattern |
|---|---|---|
| a retro session writes into a main checkout | technical | in a `Retro: ` session an Edit or Write call fails because its path is in the main checkout (the session must call EnterWorktree first); the block's text is not known yet, so no expression |
| a fix with one sighting | process | an item file has a `- fix:` line, one `- seen:` line, a status other than `urgent` and a kind other than `docs run` and `repeat` |

## May change itself

| Path | Changes |
|---|---|
| skills/edit-rules/SKILL.md | word, sentence, new sign |
| agents/rule-reviewer.md | word, sentence, new sign |
| agents/part-reader.md | word, sentence, new sign |
| agents/talk-reader.md | word, sentence |
| agents/message-reader.md | word, sentence |
| skills/retro/SKILL.md | word, sentence |

The gates cannot edit themselves: `agents/approver.md` and `agents/replayer.md` are not in this table (`rules-kit
fixed` refuses them), so a fix there goes to the Lead as a `task:` line in the closing `ГОТОВО`. A fix of the retro's
own files keeps the self-fix limits (`skills/retro/SKILL.md`, step 4).
