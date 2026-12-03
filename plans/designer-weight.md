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
not started
