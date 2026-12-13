# New helper: second opinion

BACKLOG item (agreed by the owner, 2026-12-13, «Okay»), verbatim:

- [ ] New helper `dev-kit:second-opinion`: on the owner's phrase «Друга думка» (or «Друга думка х3» for several) the
  session launches it on the current question with the files it touches; it forms its own view first, then compares
  with the session's proposal and returns the ideas worth taking; the session merges them. No separate skill: one rule
  line for the trigger. Owner, 2026-12-13 («Okay»): he often asks for such a checker by hand.
  [Work through a project lead](docs/epics/work-through-a-project-lead.md)

Success criterion: the agent file exists with its model and brief; one rule line names the trigger phrase and how the session uses the result; lint green; the BACKLOG item ticked.

## Spend

Spend: ~1% of the weekly limit, estimate; API: 0 USD

## Done

- Agent `plugins/dev-kit/agents/second-opinion.md` (opus, low): its description holds the trigger, seen by every session.
- Rule line: a row in `plugins/dev-kit/skills/manager/SKILL.md`, "Which subagent type" (brief, merge, one-line note).
- dev-kit 0.1.251, routine; BACKLOG ticked; lint green.
