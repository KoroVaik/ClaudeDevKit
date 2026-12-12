# Shorter project-lead skill: rare sections on demand

Status: started 2026-12-13 by the Lead on the owner's «так» (L: ClaudeDevKit: «Роботу над ретроайтемом запускай.»).

Source: plans/lead-compact-exp.md, «Other cause and fix proposal», point 1: the `project-lead` skill is loaded whole (134k chars, about 35k tokens) at every Lead message, though most sections are used rarely (release, push requests, heal, Discuss, Interaction, design-screen flow, hard bans). Moving rare sections to on-demand docs that the skill points to would cut about 20-25k tokens off every Lead message (about 8-10% of the Lead's spend on a busy day).

Rules: no behaviour change; every moved section keeps its text and gets a one-line pointer in the skill saying when to read it («Before <action>, read <path>»); the sections the Lead uses on most turns (message templates, owner queue, wake-up events, acceptance and merge, start a Manager) stay inline. Hooks and scripts that cite skill sections by name are updated. Rule text edits go through rules-kit:edit-rules. Another Manager (M: Ретро - звіт і розбір сесій) and M: Чекаю на відповідь замість Без змін may edit this skill too: pull main often and before handing in.

Success criterion: the skill file is at most half its current size; a reviewer finds no rule lost or changed in meaning; lint and tests green.
