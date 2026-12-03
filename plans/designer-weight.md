# web-kit designer passes bulky blocks and detached details

Source: owner via Zhratva «Discuss: Перевірка фото рецептів», 2026-12-03. Owner's words:
«пиши дев кіт ліду що є проблема з дизайнером а не сам тут фіксиш щось»; «під фото надто громіздке, як взагалі дизайнер схвалив це!?»;
«оформи нормально щоб це було частиной ворнінга а не якась окрема секція. І знову таки це проблема дизайнера який пропускає подібне».

## What happened
Board: Zhratva, docs/mockups/admin/src/dish-details-idea-photo-check.json on branch c/photo-check-talk.
1. Under a dish photo stood a bulky yellow block with a frame: a chip, a reason line and a hint line. web-kit:designer
   proposed this block itself as a fix for «the reason is easy to miss» and gave PASS; the owner rejected it at once.
2. The open details of a mark were drawn as a separate grey line under the chip, not as part of the mark. The designer
   gave PASS because «no frame, not bulky»; the owner wanted it as part of the warning.
The designer seems to check tones and the standard, but not the visual weight of a block, nor whether details belong
to their own element.

## Success criterion
The designer's check catches both cases above (a replay on the two board states gives FAIL with the right reason),
and a mockup the owner accepted still passes.

## Status
built 2026-12-04 (web-kit 0.4.11, dev-kit 0.1.172), see "Build result"

## Analysis (Lead's ВКАЗІВКА 2026-12-03: analysis only, no plugin change)

Owner: «вкажи дев кіту що потрібно докорінно змінити дизайнера і інших агентів для перевірки, щоб вони були краще
навчені і мали можливо якісь референси чи що, а не на свій погляд оцінювали».

### Why web-kit:designer gave PASS (rule lines of plugins/web-kit/agents/designer.md)
- Check 2 (designer.md:67-69) lists only mechanical defects: clipped text, baselines, a control larger than its
  neighbours, crowding, spacing, contrast. Nothing on a block's visual weight against its content, nor on details drawn
  apart from their own element. Case 1 (framed yellow block, three lines) and case 2 (grey line under the chip) hit none.
- Check 3 (designer.md:70-73) checks tones and control kinds by meaning against the standard. A yellow warn tone on a
  warning is "right", so the check passed; the standard has no rule on weight or grouping either.
- The fix rule (designer.md:84-85) says «prefer less over more ... before adding a hint or text», but nothing stops a
  fix from adding a framed block; the designer itself proposed case 1's block, and its own fix is never re-checked.
- «Be strict» works only for listed checks: with no taste rule, the model reads «no frame» as «not bulky» (case 2).
- A replay with two candidate lines (weight; detached details) turned both cases into FAIL and kept an accepted board
  (review-idea-dish-type-sides.json) PASS - the gap is in the rules, but a patch only covers these two cases.

### What the look-checking helpers lack (designer, user, sandbox and mockup checks)
1. No references: they judge by their own eye. Missing: a project gallery of owner-approved and owner-rejected looks
   (PNG + one line why), read before every judgement and compared with («closer to approved X or rejected Y?»).
   The two cases here would be its first rejected entries.
2. No design principles: the standard (Zhratva docs/standards/ui-design.md) maps tones and controls to meanings, but
   has no rules on hierarchy, weight, grouping (a detail belongs inside its element), density. An external base set
   (e.g. a known design system's guidance on alerts, chips, disclosure) could be the starting reference.
3. No feedback loop: an owner rejection of a passed board is not recorded anywhere the helpers read, so the same miss
   repeats. Each rejection should land in the gallery (point 1) automatically.
4. The designer both proposes fixes and judges them (designer.md:80-88): its own proposals get no independent check.
5. web-kit:user (agents/user.md) is blind by design and reports only confusion, not heaviness; no helper judges
   «does this look calm and light» as a goal.
6. Model: designer runs on sonnet, medium (designer.md frontmatter); visual taste may need a stronger model or a
   pairwise compare against references instead of an absolute verdict - to test in the redesign.

Status: analysis done; redesign goes through a talk with the owner (Lead).

## Owner's addition for the redesign talk (2026-12-03, via Zhratva «Discuss: Перевірка фото рецептів»)
«схоже дизайнер взагалі не задається питаннями що там будуть за данні і для чого відображать (або ховать) ту чи іншу частину».
Example: the designer judged the «⚠ Сумнівне фото» mark on one sample reason text only; it never asked how long a real AI
reason gets or why it is hidden behind a click, so wraps and bulky blocks kept reaching the board. The owner wants the
designer first to find out what data an element shows (its size and spread) and why a part is shown or hidden, and only
then judge the look.

## Owner's approval (2026-12-03, «Discuss: Перевірка вигляду за еталонами»)
The owner said «+» to this plan; every agreed point, with his words and the builder decisions, is in
[the feature file](../docs/features/check-the-look-by-references.md).
1. The designer first finds out what data a block shows and why a part is shown or hidden (feature file and board spec).
2. The designer fails a mockup without the shortest and the longest real sample of each data block.
3. A gallery of the owner's approved and rejected looks lives in web-kit as neutral mockup JSON pieces with his words
   why; each rejection of a passed look is added by the session that showed it, with no step from him; its first
   entries are the two rejected Zhratva states and one accepted board.
4. A catalogue of free components and design solutions lives in web-kit, filled first from known free design systems;
   each entry: a picture, when it fits, when not, links to free implementations, a ready mockup JSON block. Its
   structure is settled from what that collection shows.
5. A fix the designer proposes is checked by a fresh designer.
Success: the acceptance criteria of the feature file.

## Build result (2026-12-04, M: look-by-references-build)
- Built: designer.md (data and references first, real samples check 2a, weight and grouping in check 2, references line),
  design-screen loop (fresh designer on its own fixes, rejected looks go to the gallery), stage 1 real samples,
  visual-check brief; `plugins/web-kit/gallery/` (4 entries), `plugins/web-kit/catalogue/` (31 entries from Material 3,
  GOV.UK, Atlassian; Atlassian as guidance only, its packages are not free for general use), `tools/tests/test_references.py`.
- Neither rejected Zhratva state was ever committed; both gallery entries are redrawn from this plan's description.
- Acceptance replay (designer rules on sonnet, blind to the entry being judged): bulky block FAIL (weight, folded reason,
  detail apart); details line FAIL (detail outside its element); approved chip PASS; approved dispute cards PASS once the
  sample source was given. Model stays sonnet.
- Note: a board with no `authorNotes` source for its samples now fails check 2a; older approved boards need that line
  when they are next reviewed.
- Spend: ~0.5% of the weekly limit, estimate; API: 0 USD
- Pre-existing test failures unrelated to this change (date-dependent): test_retro old statuses, test_spend retro-titled session.
