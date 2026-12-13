# Shorter project-lead skill: rare sections on demand

Status: started 2026-12-13 by the Lead on the owner's «так» (L: ClaudeDevKit: «Роботу над ретроайтемом запускай.»).

Source: plans/lead-compact-exp.md, «Other cause and fix proposal», point 1: the `project-lead` skill is loaded whole (134k chars, about 35k tokens) at every Lead message, though most sections are used rarely (release, push requests, heal, Discuss, Interaction, design-screen flow, hard bans). Moving rare sections to on-demand docs that the skill points to would cut about 20-25k tokens off every Lead message (about 8-10% of the Lead's spend on a busy day).

Rules: no behaviour change; every moved section keeps its text and gets a one-line pointer in the skill saying when to read it («Before <action>, read <path>»); the sections the Lead uses on most turns (message templates, owner queue, wake-up events, acceptance and merge, start a Manager) stay inline. Hooks and scripts that cite skill sections by name are updated. Rule text edits go through rules-kit:edit-rules. Another Manager (M: Ретро - звіт і розбір сесій) and M: Чекаю на відповідь замість Без змін may edit this skill too: pull main often and before handing in.

Success criterion: the skill file is at most half its current size; a reviewer finds no rule lost or changed in meaning; lint and tests green.

## Work (2026-12-13, M: Коротші правила Lead)

- `SKILL.md` keeps the everyday sections inline; rare steps moved verbatim to files in its folder, each with a
  one-line pointer («read <file> when ...»): `restarts.md` (Restart the Lead, Restart for a plugin update, Move ask,
  Refresh an overfull Manager), `discuss.md`, `interaction.md` (also the hand step), `designed-screen.md`,
  `push-test.md`, `pushes.md` (Phone push, Reminder push, Push request, project push kinds), `limits.md`,
  `hard-bans.md` (also the permission-mode details), `takeover.md`, `crashes.md`, `start-checks.md` (docs structure,
  migrations), `pc-service-request.md`, `plugin-backlog.md`, `small-rule-edit.md`, `merge-checks.md`,
  `closed-manager-questions.md`, `background.md` (weekly docs session, schedule lines).
- Moved headings stay in `SKILL.md` as stubs with the pointer, so references by section name elsewhere still resolve
  (claude-facts.md and pc-kit's hub.md are left as they are for that reason).
- Size: 127,376 -> 63,436 characters (0.498).
- `rules-subscription.md` lists the new files (pushes and push test as talk); feature and tech docs point to the
  new files; dev-kit 0.1.243, routine.

Spend: ~1% of the weekly limit, estimate; API: 0 USD
