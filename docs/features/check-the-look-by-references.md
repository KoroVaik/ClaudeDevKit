# Check the look by references

Epic: [Check and design screens in the browser](../epics/check-and-design-screens-in-the-browser.md)

## Purpose
The helpers that judge a look (`web-kit:designer` in every check it does: mockup boards, sandbox variants and the
built screen, and the fresh designer that checks its fixes) judge it against references and the
data a block shows, not by their own taste. Why: owner, 2026-12-03, on a block the designer passed: «під фото надто
громіздке, як взагалі дизайнер схвалив це!?»; its rules then let it judge by taste on one short sample.

## Rules
### Judge against references, not taste
A look is compared with references: looks the owner approved or rejected, and outside design guidance. Before
judging a block, the designer finds out what data it shows (its size and spread) and why a part is shown or hidden,
from the project's feature file and the board spec.
Why: owner, 2026-12-03, «Discuss: Перевірка вигляду за еталонами», «так» to: the helpers judge by references and the
data, not by their own eye; his words: «а не на свій погляд оцінювали (часто хибний погляд)», «дизайнер взагалі не
задається питаннями що там будуть за данні».

### Real data first: the shortest and the longest sample
The designer fails a mockup that does not show each data block with its shortest and longest real sample (for
example the longest AI reason under a dish photo), like a test with edge cases. Why: owner, 2026-12-03, «+» to this;
the bulky block passed on one short sample.

### A gallery of the owner's decisions
The owner's approved and rejected looks are kept in one gallery shared by all projects, which the helpers read.
Why: owner, 2026-12-03: «Галерея рішень непогана ідея, можна її розвивать»; «так» to one shared gallery, since his
taste is the same in every project.

The gallery lives in the web-kit plugin, next to the catalogue. The plugin repository is public, so an entry holds no
screenshot or private data: it is a mockup JSON piece redrawn with neutral text, approved or rejected, with the
owner's words why. Why: owner, 2026-12-03: «та бажано б в плагіні...», then «+» to entries as mockup pieces with
neutral text, after the session checked that the plugin repository is public and Zhratva is private.

When the owner rejects a look a helper passed, the redrawn piece and his words why are added to the gallery by the session
that showed it, with no step from him. An entry is an example with its context, not a fixed rule: for each new case
the helper judges what that entry means there. Why: owner, 2026-12-03: «так. але для кожного випадку кожен айтем в
галереї буде трактуватись по своєму».

### A catalogue of free components and design solutions
A large set of free UI components and design solutions is found and kept, so the designer can recommend one when
it truly fits. Why: owner, 2026-12-03: «хочу щоб було знайдено дофіга безкоштоввних юай компонентів і дизайнерських
рішень, які дизайнер може радить якщо вони дійсно доречні».

The catalogue is abstract (looks, not code of one technology), with an index by component type. Each entry holds a
picture, when it fits, when it does not, links to free ready implementations, and a ready JSON block of the mockup
spec that the designer copies into a mockup and fills with real data (a copy, so no change to how parts work).
Why: owner, 2026-12-03: «це має буть абстрактна галерея ... індекс файл по типам компонентів і дизайн рішеннями де
їх застосовувать»; «може також і мокапи підготувать щоб дизайнер мокпів міг показувати ідеї відразу з данними»;
«так мокапи є джсони які білдяться, там і приймають дані».

The catalogue is first filled from known free design systems (for example Material, GOV.UK, Atlassian), which give
pictures and when to use each piece; the catalogue's structure is settled from what that collection shows. Why:
owner, 2026-12-03: «так і відповідно стане ясно яка має буть архітектура».

### The designer's own fix is checked by a fresh designer
A fix the designer proposes is judged by another, fresh designer before it reaches a board. Why: owner, 2026-12-03,
«+»; the bulky yellow block was the designer's own fix and nobody checked it.

### Builder decisions (settled by the session, not by the owner)
- Readers: the designer and the fresh designer read the gallery; only the designer recommends from the catalogue.
  `web-kit:user` stays blind (its own rule), so it reads neither.
- Verdict form: the designer names the closest gallery entries (approved and rejected) and says which the look is
  nearer to and why, instead of a verdict on its own eye.
- Real samples come from the project's data (its database or source pages), and the board spec says where each
  sample came from; an invented sample does not count.
- Gallery entry: the neutral mockup JSON piece, approved or rejected, the owner's words why, the kind of project
  (not its name) and the date; the gallery's index lists entries by component type, like the catalogue.
- Weight and grouping principles come from the catalogue's design-system guidance, not from a new project standard.

## Acceptance criteria
- The designer checks a board or variant: its report has one `References:` line naming the closest approved and
  rejected gallery entries, or "no close entry".
- A look nearer a rejected entry in the way its why names gets a FAIL line.
- A board whose data block lacks its shortest and longest real sample, or whose spec does not say where a sample
  came from, fails check 2a (real samples).

## Built in
- `plugins/web-kit/agents/designer.md`
- `plugins/web-kit/skills/design-screen/SKILL.md`, `plugins/web-kit/skills/design-screen/stage1-mockup.md`, `plugins/web-kit/skills/visual-check/SKILL.md`
- `plugins/web-kit/gallery/`, `plugins/web-kit/catalogue/`
- Tests: `tools/tests/test_references.py`
