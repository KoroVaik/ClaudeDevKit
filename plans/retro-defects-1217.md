# Three retro scan defects from BACKLOG.md

Status: started 2026-12-17 by the Lead (defects, no owner ask).

Items (BACKLOG.md, last three entries; remove them there when fixed):
1. The talk scan counts bold or italic title lines as sentences (`plugins/rules-kit/scripts/talk.py:151-154`; `agent-kit/hooks/word-caps.py:30` already skips them).
2. The replay writes a problem packet from an empty first part when a `seen:` line names no lines or agent (`plugins/rules-kit/scripts/fixes.py`, the root fallback).
3. The talk scan takes a status line at a task notification as the agent reply (`plugins/rules-kit/scripts/talk.py`, where it closes the owner turn).

Success criterion: a test for each case fails before and passes after; rules-kit bumped with its release mark.
