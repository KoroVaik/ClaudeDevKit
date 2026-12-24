# Run a task through the process

Part of the [ClaudeDevKit product](../product.md).

## What it gives

An agent given a task follows a fixed development process instead of skipping steps: plan, code, review,
test, update the docs. The `dev-kit` manager and task skills (`fix-bug`, `new-feature` and the others)
run the process; generic agents (coder, reviewer, investigator) do the steps.

Example, a bug report from your words to the reviewed fix: [README, "Example"](../../README.md#example).

## Slots

The core lists the process steps in [slots](../../plugins/dev-kit/slots.md). An extension plugin fills
slots in its own `slots.md` (`| Slot | Skill |`, skill as `<plugin>:<skill>`). The manager reads these
tables, not skill descriptions. A project may override a slot in its profile
([sections](../tech/project-profile.md)).

## Features

- [Start and stop the app](../features/start-and-stop-the-app.md)
- [Launch only the project's own agents](../features/launch-only-the-projects-own-agents.md)
- [Stop the known Windows shell traps](../features/stop-the-known-windows-shell-traps.md)
- [Run long commands in the background](../features/run-long-commands-in-the-background.md)
- [Stop an rm the safety check holds](../features/stop-an-rm-the-safety-check-holds.md)
- [Push to main after the owner's yes](../features/push-to-main-after-the-owners-yes.md)
- [Solve a hard core problem](../features/solve-a-hard-core-problem.md)
- [Clean up scripts made for the owner](../features/clean-up-scripts-made-for-the-owner.md)
- [Keep replies within the word caps](../features/keep-replies-within-the-word-caps.md)
- [Keep common agent rules in agent-kit](../features/global-rules-plugin.md)
- [One look for service lines](../features/one-look-for-service-lines.md)

## Not written yet

The skills of the manager, `fix-bug`, `new-feature`, `brainstorm`, `discovery-round`, `showcase`,
`maintain-project-docs`, `edit-rules` and the generic agents have no feature files. Their rules stay in
the skill and agent files (`plugins/dev-kit/skills`, `plugins/dev-kit/agents`; `edit-rules`: `plugins/rules-kit/skills/edit-rules`) until a feature is written from them.
