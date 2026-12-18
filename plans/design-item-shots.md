# A «Design:» session shows the item's screenshot every time

The owner (2026-12-18, «Design: Виправлення перед пілотом» of Zhratva): «Чому ти ігнориш правила?»; «Нехай тоді лід
підфіксить це все і перезпустить дизайн сесію бо набридло це». The owner waits: L: Zhratva starts a new «Design:»
session right after this release.

Cause: the session wrote about an item twice with no screenshot and at length, though "Two messages per item" of
`plugins/dev-kit/skills/project-lead/design.md` already asks for the shot. The rule text alone did not hold.

1. Build the entry «"Design:" session: every mention of an item carries its screenshot, a skipped item is labelled in two
   parts» of [IDEAS.md](../IDEAS.md), agreed by the owner with its part (3), into "Two messages per item" of design.md.
2. A hook that sends a «Design:» session's reply back when it has a line «Беру айтем», «Пофіксив», «Наступний айтем» or
   «Скіпаю» and this turn sent no picture with SendUserFile. Only for a session named `Design:`; it names what is
   missing, sends back at most once per turn (no loop), and a hook error lets the reply pass. Look whether an existing
   Stop hook of dev-kit can hold it before adding a new one.
   Mind: by the rule the «Беру айтем» and «Пофіксив» lines may stand only as the shot's caption (the SendUserFile call), and one
   «Скіпаю» line may need no second shot when «Наступний айтем» of the same turn has one.

Success criterion: replaying the two bad replies of that session (transcript
C:/Users/korov/.claude/projects/C--Users-korov-MyRepositories-Zhratva-design-sandbox/f420e14a-e761-42d9-9772-6d11b51c7a87.jsonl,
read only) the hook sends both back; its good replies with a shot, and replies of other session kinds, pass; tests for
each case; lint green; the entry leaves IDEAS.md; dev-kit bumped once.

Result (dev-kit 0.1.286): both parts built; the check is `plugins/dev-kit/scripts/design_shots.py`, run by the existing Stop
hook `lead-reply-form.py`. Replay of the transcript: 30 replies, exactly the two bad ones sent back. Lint and all tests
green; the rule review's findings fixed. Not tested: a live «Design:» session.

Spend: ~0.1% of the weekly limit, estimate; API: 0 USD
