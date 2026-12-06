# Talk: the retro report

Status: built 2026-12-06 by M: retro report (dev-kit 0.1.190, rules-kit 0.1.16, spend-kit 0.1.15); waits for the Lead's merge.
Spend: ~0.5% of the weekly limit, estimate; API: 0 USD

Build notes:
- `rules-kit report` prints the file path, then `offer: <question>` or `offer: none`: the Lead runs it once and asks that line, so the report is built once.
- `--all` keeps one report for all projects in the same shape (plus the experiments), not one block per project.
- Each retro run re-titles the open items whose titles break the plain-words rule (a standing rule: after the first run there are none left).
- An empty period before (units 0, its transcripts deleted) counts as no period before: no bracket, no comparison column.

Owner's words (2026-12-05, L: ClaudeDevKit): «Коли питаєш також вказуй скіки там цікавих айтемів або ще якось, щоб я не читав майже пустий репорт.» Then: «Тоді запусти обговорення. Треба цей звіт проговорити, бо там якась каша, непонятно з чого.»

Report shown: `rules-kit report --project C:/Users/korov/MyRepositories/ClaudeDevKit --days 3` (a copy: C:/Users/korov/.claude/jobs/e173b177/tmp/retro3d.md). The Lead's open idea, not yet approved: the Lead's question «Показати звіт ретро?» names the number of problems and the limit spend (for example «12 проблем, 20% ліміту»).

Owner's direction (2026-12-06): «Хочу щоб в звіті було коротке самепі по самом цікавом і важливом. І далі деталі без купи лишнього тексту і того що дійсно не має сенсу».

## Owner's approval

The owner said «Так» 2026-12-06 to the short plan: (1) a short summary of concrete cases on top; (2) a two-line title with the spend of this window and the previous one; (3) details as two tables, problems and where the limit went, with a «решта» row, no repeats or labels; (4) problem names in plain words with Lead, Manager, помічник; (5) the Lead offers «Показати звіт ретро? 20% ліміту, 3 цікаві випадки» and does not offer it with no cases. The points below are the detail for the builders.

Agreed in the talk:
- 2026-12-06, «А»: the report opens with a short summary of concrete cases, not counters. Shape: title line with the share of the limit and the previous window's share; then up to 4 one-line cases: the most costly items with their share, a helper whose run price grew, the most frequent problem with its count, fixes not yet checked. Counters stay only in the details.
- 2026-12-06, «Ок»: the title is exactly two lines, no other text: `# Ретро <project>, <dd.mm> - <dd.mm>` and `Витрачено <N>% тижневого ліміту (попередні <days> дні: <M>%)`. N is spend in this window only.
- 2026-12-06, «Ну ок» to the example file (copy of the shape below): details are two tables and nothing else.
  - «Проблеми»: one table (no split into spend and work); columns Проблема | Разів | Ліміту | Стан. Разів counts sightings in this window only. Ліміту is the item's share in the window, «-» when not measured. Стан is «виправлено, не перевірено» or «ще не виправлено» (replaces «чекає», see below). No bracket labels of the rule set. Titles in plain Ukrainian with the owner's role names (Lead, Manager, помічник, кодер), no English words or tool names.
  - «Куди пішов ліміт»: helpers and session instructions in one table sorted by share; columns Що | Ліміту | Порівняно з минулими N днями («запуск дорожчий», «новий» or empty); a helper row names its model and run count; a last row «Решта роботи» so the rows add up to the title's share.
  - Removed: the «Найбільше» section and any other repeat of a row.
- 2026-12-06, «Так»: the Lead's offer names the spend and the number of summary cases: «Показати звіт ретро? 20% ліміту, 4 цікаві випадки». With no case for the summary, the Lead does not offer the report. This replaces the Lead's open idea above (count of problems).

Settled by the session from the owner's words (closing check, 2026-12-06):
- Summary lines, in this order, at most 4: (1) «Найдорожче: <row> (<share>%) і <row> (<share>%)» - the top 2 rows of «Куди пішов ліміт», always shown, not counted as a case; (2) helpers whose run got pricier, one line naming all of them; (3) the problem with most sightings in the window, only if it has at least 2, ties by higher share then title; (4) fixes not yet checked, one line naming all of them. A «case» is a line of kind 2-4; the Lead's offer counts these. Each line reuses the table's own title text, no new wording.
- The case count and the spend come from the same report code before the offer (a count output of `rules-kit report` or the `due` step), so the Lead names them without building the report twice. With 0 cases the report is not offered and the due date moves on as after a shown report.
- «Разів» counts sightings dated in the window (filter `seen:` lines by date), like the share already does.
- Plain titles: the retro title rule (plugins/rules-kit/skills/retro/SKILL.md:118) adds «role names Lead, Manager, помічник, кодер; no English words or tool names»; the next retro run re-titles the open items once. The report shows titles as stored.
- «Решта роботи» = the title's units minus the units of the rows shown, with no unit counted in two rows (the builder checks in spend.py `collect` whether a helper's units also sit in a skill's and attributes each unit once), so the rows add up to the title's share. All rows are kept (no top-5 cut), the «~» and «(приблизно)» marks go.
- «Проблеми» order: «виправлено, не перевірено» first, then by sightings in the window, then by share; at most 10 rows. The «Ліміту» column is left out when no row has a share. «Стан» words: «виправлено, не перевірено» and «ще не виправлено».
- Edge cases: no spend data - title line 2 is «Витрати невідомі», no summary line 1; no previous window - no bracket; days declined (1 день, 2-4 дні, 5+ днів); an empty table is left out; «новий» = a helper and model, or a session instruction, that did not run in the previous window.
- Scope: the all-projects report (`--every`) uses the same shape per project; the Lead's offer at plugins/dev-kit/skills/project-lead/SKILL.md:1333 and the «покажи ретро» path change to the new offer text; old `report_biggest` and the split by SPEND_TITLE go.

Goal of the talk: what the owner finds unclear in the report, what it should show and how, and how the Lead asks about it. Success: an «Owner's approval» section here with every agreed point.
- «Запуск дорожчий» (column and summary line 2) = any rise of units per run against the previous window, as `grew` in spend.py now.
- Case count is at most 3 (summary line 1 is not a case); the offer's «4» in the owner's example is only an example number.
- No spend data: the offer is «Показати звіт ретро? <N> цікаві випадки» with no share, and «Куди пішов ліміт» is left out.
- «покажи ретро» from the owner shows the report even with 0 cases.
