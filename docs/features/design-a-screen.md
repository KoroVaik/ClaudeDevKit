# Design a screen

Epic: [Check and design screens in the browser](../epics/check-and-design-screens-in-the-browser.md)

## Purpose
A screen is designed in two stages, so the owner approves how it looks before it is built and the built
screen is polished on real components.

## Rules
### Stage 1: a mockup the owner approves
The `design-screen` skill first makes a mockup that the owner approves. The approval is recorded in the
feature file. The exception is a «Design:» session: it builds a new screen at once as a live page on the owner's data,
and his «так» to that page, saved as its shots, is the approved design.
A page with no server part yet starts as a live draft page on made-up data and gets real data when its server part
appears. Why: owner, 2026-12-17: «окей, нехай так».

### Stage 2: polish in the design sandbox
Then the screen is polished on real components in the design sandbox. Each show is prepared by
a fresh `web-kit:user` and `web-kit:designer`, with `web-kit:sandbox-builder` and `web-kit:shot-taker` in
stage 2.

### Mockup pages come from JSON specs
`web-kit-mockups` builds the mockup pages from JSON specs; the format is in
[the spec format](../../plugins/web-kit/skills/design-screen/spec-format.md).

The project's facts (mockups folder, palette, languages, sandbox URL, checks, shot window) go in its
profile ([sections](../tech/project-profile.md)).

### A built screen is shown in the chat that designed it
The «Discuss:» chat where you approved the mockup builds the screen through helpers and shows you each state of it next to
its mockup, asking «так» / «є питання»; your remarks are fixed there. Before you see it, helpers that did not build it
judge the look against the mockup and real references, and a state that moves is shown with a clip. Each paired picture
carries its state on top and «Мокап» / «Зроблено» over its halves (`web-kit-pair`). The screen checks run in a headless
browser when the session has no other; none is skipped silently. A remark that needs a structure no mockup draws is drawn and
approved first; a mockup helper's brief lists the only shell commands it may run.
Why: owner, 2026-12-24: one idea stays in one chat ([Hand work to the project lead](hand-work-to-the-project-lead.md)).
The references and clips: owner «так», 2026-11-26, after a wide glow that any photo of the real thing would have ruled
out reached him. The labels: owner, 2026-11-25: «На картинці має бути підпис!!!!!». The background checks: owner «так»,
2026-11-23: they were skipped silently. The helper's commands: owner, 2026-12-04, on permission prompts on his phone:
«Якого хера воно вилазить мені тут!?!?!?!?!».

### A live design session writes two messages per item
In a «Design:» session each thing you want fixed gets two short messages, each with a picture of the screen:
«**Беру айтем:** <що>. <що зроблю>» at the start and «**Пофіксив:** <що змінилось>, бо <чому>» after the fix, with the
link to open it. No report list, no checks, no lines about helpers unless something broke. When the session stops for your look, it asks one question
(«так добре?»).
A skipped item gets two parts: «**Наступний айтем:** <що за айтем>» and «**Скіпаю:** <чому>». Every mention of an item,
a question about it too, comes with its picture and one plain sentence on what it is. A reply with one of these
lines and no picture sent in that turn is sent back to the session by a hook.
«Беру айтем» comes before the session starts changing the screen; a hook reminds the session once when it forgot. While
you tune an item already taken, no new «Беру айтем» comes.
A helper first confirms that the picture shows the thing the message is about; when your data has none, you get an example
marked as made up. One screen at a time: another screen comes only after your «так» to a question about the current one,
and a «так» to another question does not count. Why: owner, 2026-12-24: «І не треба мені наступний скрін показувати,
поки ми з одним розбираємось»; an empty «Історія» was sent for an item about ratings.
Why: owner, 2026-12-18: «Тут купа лишнього тексту»; «пишеш там, типу, беру роботу айтем такий-то, фікситиму це і
скріншот. Далі пишеш, пофіксив ось це, тому що то-то»; «Не просто беру, а беру айтем»; «має бути логічно окрема
підсекція, чому ти скіпаєш цей айтем, щоб було зрозуміло, що ти його реально скіпаєш». The hook: the written rule alone
did not hold, «Чому ти ігнориш правила?».

### A look choice is one small set of one screen
You get at most four pictures of one and the same screen: how it was, the recommended look, two more variants. The other
variants and screens stay in the live sandbox and come only when you ask.
Why: owner, 2026-12-24: «Щось багато ти мені наспамив картинок. Давай по черзі.», then on one look alone: «показуй фото,
як було, який варіант є, і ще пару варіантів. Бо що я тут маю тобі сказати, я не знаю.»

### A mix of pictures you saw is judged by eye
When you ask for something between two pictures, or like one of them with a change, the designer compares the result with
those pictures and your words before you get it. A mix that looks like only one of them is redone.
Why: owner, 2026-12-24: «Я ж попросив щось середнє взяти, а ти взяв коричневе.»

### A direction gets a few levels to choose from
When your words give only a direction («синьоватим», «менше»), the session prepares 3-4 levels between today's look and
the value your words point at, drops the ones with a visible risk and sends at most three, naming its own pick and why. The
level you choose then goes to the other screens. An exact value you name gets one picture.
Why: owner, 2026-12-25: «Надто синій. Ану, зроби декілька відтінків між синім і зеленим [...] І я хочу, щоб ти сам також
думав, а не я тобі все вказував, що робити.»

### A rebuilt screen matches its approved neighbour
Before you see a rebuilt screen, it is compared with the approved screen one step earlier in the flow: the parts both have
keep their place and look, and controls that stand together are judged as one group.
Why: owner, 2026-12-25: «Мені щось не подобається розміщення кнопок. [...] воно взагалі стрьомно виглядає. Дивно, що це
ти вважаєш нормальним.»

### Your idea about a look is judged, not just agreed with
You propose a look in a «Design:» talk or ask what the session thinks of it: it first says what is measured wrong on the screen
(or that nothing is), then what is only taste, then what your change makes worse. A trial comes when seeing it helps you judge, or when you want it.
A plain «зроби ширше» is done at once.
Why: owner, 2026-12-25: «Ти погодився бо я так запропонував?».

### The values set on the screen are the ones that go into code
In a «Design:» session the values set in the tweak popup when you write are the ones that go into code, whatever your
message is about; values read earlier or the defaults never do.
Why: owner, 2026-12-18: «ти маєш завжди брати актуальні значення, які встановлені. Бо я можу відповідати що завгодно і
разом з цим поміняти значення.»

### The tweak popup shows only the place being tuned
In a «Design:» session, when a new place gets its sliders, the controls of earlier, settled places are put away; their
values keep working.

### The designer judges what a change dropped
In polish on real components and in a «Design:» session the designer also gets the shot from before
the change. For each part that vanished (an icon, a label, a count) it says: better without it, or bring it back. The decision is the designer's; nothing is kept
only because it was there.

### Designer findings come with their shots
When the designer's findings go to you, each shot that has a finding comes with them, its caption saying in plain words
what is wrong on it; findings never come as text only.
Why: owner, 2026-12-17: «Коли дизайнер повертає свої висновки, нехай повертає і скріншоти, з якими він працював. Із
підписами, що на кожному із них не так.» With text only he could not tell which place each finding was about.

## Acceptance criteria
- Outside a «Design:» session the owner is shown a mockup of the screen before any build and approves it; the approval is in the feature file.
- Then the owner is shown shots of the screen on real components from the design sandbox.
- A choice between three or more variants comes as at most four pictures of one screen, the first one today's look.
- You ask a «Design:» session for a new screen: you get a live page to open, not a drawn board.
- You ask a «Design:» session for a mix of two palettes: the result you get visibly takes from both.
- An item is about a mark your data does not have: the picture shows an example with the mark, called made up.
- An item on another screen waits: you are asked whether the current screen stays, and the next one comes after your «так» to that.
- You name two things to fix on one screen in a «Design:» session: you get four messages, each with a picture, and no helper lines.
- A «Design:» session skips an item: you see what the item is with its picture, and apart from it why it is skipped.
- You move a slider in a «Design:» session and write about something else: the code gets the moved value.
- A second place gets sliders in a «Design:» session: the popup shows only its sliders, and the first place keeps its look.
- A rebuilt card loses its icon: the designer's report names the icon and says whether to bring it back.
- A mockup page is built from a JSON spec with `web-kit-mockups`.
- The designer's findings go to the owner: each shot with a finding is sent, its caption naming what is wrong on it.

## Built in
- `plugins/web-kit/skills/design-screen`
- `plugins/web-kit/browser-checks.md`
- `plugins/dev-kit/skills/project-lead/design.md`
- `plugins/dev-kit/skills/project-lead/designed-screen.md`
- `plugins/dev-kit/hooks/design-start.py`
- `plugins/dev-kit/hooks/lead-reply-form.py`
- `plugins/dev-kit/scripts/design_shots.py`
- `tools/tests/test_design_shots.py`
- `plugins/web-kit/scripts/build-mockups.mjs`
- `plugins/web-kit/bin/web-kit-mockups`
- `plugins/web-kit/scripts/pair.mjs`
- `plugins/web-kit/bin/web-kit-pair`
- `plugins/web-kit/agents/designer.md`
- `plugins/web-kit/agents/user.md`
- `plugins/web-kit/agents/sandbox-builder.md`
- `plugins/web-kit/agents/shot-taker.md`
- `tools/tests/test_build_mockups.py`
- `tools/tests/test_design_start.py`
- `tools/tests/test_pair.py`
