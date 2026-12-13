# Retro talk check pairs an owner question with a later event reply

BACKLOG defect: the retro's talk check pairs an owner question with a later event reply (a wake marked `isMeta` opens no
turn, `plugins/rules-kit/scripts/parts.py:158`) and misses «якому» in `plugins/rules-kit/scripts/talk.py:97`.
Feature: docs/features/fix-agent-problems-in-the-retro.md.

Success: a test where an owner question is followed by an event wake (isMeta) and then the agent's reply to the event:
the check pairs the question with the agent's reply to the owner, not the event reply; «якому» is caught; the BACKLOG
item is closed; version bumped as the repo's `.claude/dev-kit.md` says.

Spend: ~1% of the weekly limit, estimate; API: 0 USD
