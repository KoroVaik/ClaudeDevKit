# Check the look by references

Epic: [Check and design screens in the browser](../epics/check-and-design-screens-in-the-browser.md)

## Purpose
The helpers that judge a look (`web-kit:designer` and the other look checks) judge it against references and the
data a block shows, not by their own taste. Analysis of the miss that started this: [plan](../../plans/designer-weight.md).

## Rules
### Judge against references, not taste
A look is compared with references: looks the owner approved or rejected, and outside design guidance. Before
judging a block, the designer finds out what data it shows (its size and spread) and why a part is shown or hidden.
Why: owner, 2026-12-03, «Discuss: Перевірка вигляду за еталонами», «так» to: the helpers judge by references and the
data, not by their own eye; his words: «а не на свій погляд оцінювали (часто хибний погляд)», «дизайнер взагалі не
задається питаннями що там будуть за данні».

### A gallery of the owner's decisions
The owner's approved and rejected looks are kept in one gallery shared by all projects, which the helpers read.
Why: owner, 2026-12-03: «Галерея рішень непогана ідея, можна її розвивать»; «так» to one shared gallery, since his
taste is the same in every project.

### A catalogue of free components and design solutions
A large set of free UI components and design solutions is found and kept, so the designer can recommend one when
it truly fits. Why: owner, 2026-12-03: «хочу щоб було знайдено дофіга безкоштоввних юай компонентів і дизайнерських
рішень, які дизайнер може радить якщо вони дійсно доречні».

## Acceptance criteria
- A replay of the designer on the two rejected Zhratva board states gives FAIL with the right reason.
- A board the owner accepted still passes.
