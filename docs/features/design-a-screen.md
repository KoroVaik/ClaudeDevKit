# Design a screen

Epic: [Check and design screens in the browser](../epics/check-and-design-screens-in-the-browser.md)

## Purpose
A screen is designed in two stages, so the owner approves how it looks before it is built and the built
screen is polished on real components.

## Rules
### Stage 1: a mockup the owner approves
The `design-screen` skill first makes a mockup that the owner approves. The approval is recorded in the
feature file.

### Stage 2: polish in the design sandbox
Then the screen is polished on real components in the design sandbox. Each show is prepared by
a fresh `web-kit:user` and `web-kit:designer`, with `web-kit:sandbox-builder` and `web-kit:shot-taker` in
stage 2.

### Mockup pages come from JSON specs
`web-kit-mockups` builds the mockup pages from JSON specs; the format is in
[the spec format](../../plugins/web-kit/skills/design-screen/spec-format.md).

The project's facts (mockups folder, palette, languages, sandbox URL, checks, shot window) go in its
profile ([sections](../tech/project-profile.md)).

### A built screen is reviewed in its own discussion
When a Manager has built a designed screen, the Lead starts a «Discuss: <feature>» session for the review; the
Manager waits for fixes from it. The discussion shows each state of the built screen next to its mockup and asks
«так» / «є питання»; your remarks go straight to the Manager. The look is judged against real references first,
and a state that moves is shown with a clip. Each paired picture carries its state on top and «Мокап» / «Зроблено»
over its halves (`web-kit-pair`). A Manager started in the background runs the screen checks in a headless browser
or hands them on; none is skipped silently.
Why: owner, 2026-11-25: «Не дуже мені подобається те що через керівника я буду обговорювать мокап», then «Так. Це
найкращий варіант. Керівник дає дозвіл чайлд сесія спілкуваться». The references and clips: owner «так», 2026-11-26,
after a wide glow that any photo of the real thing would have ruled out reached him. The labels: owner, 2026-11-25:
«На картинці має бути підпис!!!!!». The background checks: owner «так», 2026-11-23: they were skipped silently.
A remark that needs a structure no mockup draws is drawn and approved in the review discussion; the Manager only
builds approved mockups, and a mockup helper's brief lists the only shell commands it may run. Why: owner,
2026-12-04: «А чому менеджер взагалі мокапи малює? Це ж відповідальність обговорення»; helper shell commands raised
permission prompts on his phone: «Якого хера воно вилазить мені тут!?!?!?!?!».

## Acceptance criteria
- The owner is shown a mockup of the screen before any build and approves it; the approval is in the feature file.
- Then the owner is shown shots of the screen on real components from the design sandbox.
- A mockup page is built from a JSON spec with `web-kit-mockups`.

## Built in
- `plugins/web-kit/skills/design-screen`
- `plugins/web-kit/scripts/build-mockups.mjs`
- `plugins/web-kit/bin/web-kit-mockups`
- `plugins/web-kit/agents/designer.md`
- `plugins/web-kit/agents/user.md`
- `plugins/web-kit/agents/sandbox-builder.md`
- `plugins/web-kit/agents/shot-taker.md`
- `tools/tests/test_build_mockups.py`

## Open
- [ ] Check the built-screen review by replaying the Prishch review prompt (needs a Unity run there; not tested live).
