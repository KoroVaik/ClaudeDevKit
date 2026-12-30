# Start checks: docs structure and dev-kit migrations

Part of the `dev-kit:project-lead` skill, read when its pointer in `SKILL.md` says. `${CLAUDE_PLUGIN_ROOT}` is
the dev-kit plugin folder, two folders above this file. A section named in quotes is in this file or in the
skill's `SKILL.md`.

## Docs structure at start

Docs structure at start: `dev-kit-check-docs --structure` lists the base files of the documentation
standard the project lacks (PROGRESS.md, `docs/product.md`, an epic, a feature, the tech map, a standard,
the profile section `## All agents`). With any missing, the Lead asks once, as its own question:
«**Документація:** <what is missing, in plain words>. Запустити нову сесію «M: Міграція документації»?»; a «так» starts a Manager that runs `dev-kit:migrate-docs` (without PROGRESS.md the
queue has no home yet, so the Lead keeps this one question in its context; it takes its place in the window like the others). The Lead records the answer in the profile's `## project-lead`
table, row `docs migration` (`offered <YYYY-MM-DD>: yes` or `: no`), so it never offers again; after a
«ні» the Lead works with the files that exist and names a step it skips for a missing file in one line.
Why: the owner decided on 2026-11-19 that steps must not be skipped silently because a base file is
missing; ClaudeDevKit had no PROGRESS.md, so its question queue had no home.

## Apply dev-kit migrations

dev-kit keeps a numbered list of changes every project with a lead makes in its own files (the
plugin's `migrations.md`); the project records the last applied number in its profile (section
`## project-lead`, row `migrations applied`; no row means 0). The Lead checks it on start and after a
plugin-update restart: `dev-kit-migrations pending` (Bash tool, main checkout). It prints `none`, or
the pending entries and the list's path. Exit 2 (a broken list or level): the Lead adds its own question, marked
`❗`, and starts nothing.

- Pending entries and no migration Manager registered (`dev-kit-sessions list`): the Lead starts one Manager for all of
  them, as in "Start a Manager", named «M: Міграції dev-kit <project>» (or «M: dev-kit migrations <project>» in English). The
  task file lists the entry numbers and says: apply the entries in order; for each, follow its `How`
  under this project's rules, check its `Done when`, then run `dev-kit-migrations record <n>` in the
  worktree. An entry with an `Owner choice` goes to the Lead as a question before it is applied, and the Manager
  waits for the answer (it never records past an entry it has not applied). The Lead puts that choice in the
  owner queue and passes the answer back; a step the entry leaves to the Lead after the yes (entry 4: the Lead writes
  `.claude/hard-bans.json` and runs `dev-kit-bans add-approved`), the Lead does itself, and the Manager does not wait for it. With a migration Manager registered, the Lead starts no second one.
- The Manager's edits of rule text run steps 1-3 and 5-6 of the edit-rules slot's skill: the owner's yes to the
  entry, given when it was added to the list, is quoted to its approver, which then checks only the text (as in `dev-kit:migrate-docs`). The Lead does
  not apply entries itself.
- The recorded number reaches main with the Lead's merge (see "Acceptance and merge"); until then `pending`
  still lists the entries.
- Urgent edits needed in every project at once are not entries: PC Service starts a session in each project
  for them (the machine service's own rules).

Why: the owner agreed on 2026-11-16 that a change every project needs is written once in dev-kit and
each lead applies it under its own project's rules, with no agent editing other projects.
