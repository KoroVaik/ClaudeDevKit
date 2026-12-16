# A mistake is admitted in one standard form, with its fix

Owner, 2026-12-16, in the Lead's chat, after he had to ask twice «Помилка буде повторюватись?» and «Я не повинен
взагалі це питання задавать!!!!!»:
- «Ок» to: «Записати: хук не пропускає відповідь, що визнає помилку без причини й правки правила? (плагін agent-kit,
  пряма правка)» and to «Записати: у питаннях Lead час лише годинником («о 16:00»), ніколи «через N год»? (плагін
  dev-kit, пряма правка)»;
- «Але додай в хук і інші патерни визнання помилки. Або застав агента визнавать помилку якось стандартизовано».

## Build

1. agent-kit: a standard form for admitting a mistake in any session: a first line «**Помилка:** <що сталося>», then
   the cause in one sentence, then the rule-edit question «Записати: ...?» (rules.md «Process mistakes», «Message
   forms» table). Never an admission without cause and fix.
2. agent-kit hook (Stop, like puzzled-marks / word-caps): a reply that admits a mistake - the standard line or common
   phrases in Ukrainian and English (моя помилка, я помилився, ти правий, маєш рацію, не помітив, пропустив, забув,
   вибач, my mistake, I was wrong, you're right, I missed, sorry...) - but lacks the cause or a «Записати:» question is
   sent back once with the form to use. Tests with real examples from L: ClaudeDevKit 2026-12-16 (12:05 «Так, моя
   помилка: цифру «14 год» я написав о 01:45 і потім не оновив.»).
3. dev-kit project-lead «The question form»: a time in a question or its reason is a clock time («о 16:00»), never a
   relative one («через N год», «ще N год»): a queued question is shown unchanged for hours. A rule-edit question for a
   pointed-out mistake takes place 1 of the window in the same reply (ahead of others).

Success: the hook catches the 12:05 example and passes a reply in the standard form; rules through the edit-rules
slot; versions bumped; full tests and lint green.

## Done

- agent-kit 0.2.13: «Process mistakes» sets the form (mistake line, cause, rule-edit question; after a role's own
  first line); «Message forms» row `templates.mistake`; «After a correction» exempts the form; Stop hook
  `hooks/mistake-form.py` blocks once (tests `tools/tests/test_mistake_form.py`, the 12:05 example caught). The
  owner's `~/.claude/agent-kit.json` got `templates.mistake` «**Помилка:** <що сталося>» (local).
- dev-kit 0.1.262: project-lead «The question form»: clock times only; a rule-edit question for a pointed-out mistake
  takes place 1.
- Rule reviewer (sonnet): cause check, Lead first line, «no apology» clash, block rationale - fixed.

Spend: ~0.1% of the weekly limit, estimate; API: 0 USD
