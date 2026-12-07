# dev-kit migrations

Changes that each project with a lead must make in its own files when dev-kit moves on. Entries are numbered 1, 2, 3... in
the order they were added and are never renumbered or removed. A project's applied level is kept by `dev-kit-migrations`;
an agent applies each pending entry under the project's own rules (its CLAUDE.md), then records the level.
Who applies them and when: `dev-kit:project-lead`, "Apply dev-kit migrations". An entry is added only after the
owner's yes; a choice that differs per project goes in `Owner choice`.

## 1. Record the applied migration level in the profile

- Added: dev-kit 0.1.44
- What: The project profile `.claude/dev-kit.md` gets, in its `## project-lead` section, a `| Setting | Value |` table with the row `| migrations applied | <n> |`, so the lead knows which entries are done.
- How: Create the profile and the section if they are missing (a new profile starts with a `# dev-kit profile` heading). Write the row with `dev-kit-migrations record <n>`, where n is the number of the last entry applied; nothing else changes. The project's CLAUDE.md rules for editing rule text apply, and rule text is edited through `rules-kit:edit-rules`.
- Owner choice: none
- Done when: `dev-kit-migrations pending` prints `none` (or lists only entries above 1).

## 2. Rename the design profile sections (projects that enable web-kit)

- Added: dev-kit 0.1.49
- What: web-kit 0.2.0 merged its design skills and agents: `web-kit:design-screen` replaces draw-mockup and design-sandbox, the agent `web-kit:user` replaces mockup-user and app-user, the agent `web-kit:designer` replaces design-critic and mockup-checker. Their sections in the project profile `.claude/dev-kit.md` move to the new names.
- How: In a project that enables web-kit, merge `## mockup-user` and `## app-user` into one `## user` section and add to it, written once per project, the onboarding text the user agent reads: who the user is, what the app is for, its sections (taken from `docs/product.md` and the epics). Merge `## draw-mockup` and `## design-sandbox` into `## design-screen`. Move any `## design-critic` or `## mockup-checker` section to `## designer`. Keep each section's content; drop only exact repeats. Elsewhere in the profile (the `## manager` table, other sections' text), replace the old skill and agent names with the new ones. A project without web-kit changes nothing and only records the level. The project's CLAUDE.md rules for editing rule text apply, and rule text is edited through `rules-kit:edit-rules`.
- Owner choice: none
- Done when: the profile has no `## mockup-user`, `## app-user`, `## draw-mockup`, `## design-sandbox`, `## design-critic` or `## mockup-checker` section, and no old skill or agent name is left in it (`python -X utf8 tools/lint.py` in the plugin repo shows no error for the project).

## 3. Propose the hard bans once

- Added: dev-kit 0.1.50
- What: The owner is asked once per project whether to add the deny rules of `dev-kit:project-lead` "Hard bans", so the one-time proposal is tracked by the applied level instead of a promise nobody checks.
- How: Read the project's committed `.claude/settings.json` on main. If it already holds the deny lines of "Hard bans" that fit this project (each Bash line with its PowerShell twin), nothing is asked. Otherwise fill the set for this project: put the real data folders and the owner's database file in place of the placeholders or drop those lines, drop the docker lines where the owner runs no containers. The filled lines go to the Lead as the owner choice. No agent writes them: on a yes the Lead gives the owner the hand action to add them to `.claude/settings.json` on main, and the Manager does not wait for it. Either way the Manager writes the answer in the profile's `## project-lead` table, row `| hard bans | accepted <date> / declined <date> / already present |`, then records the level. The project's CLAUDE.md rules for editing rule text apply, and rule text is edited through `rules-kit:edit-rules`. Replaced by entry 4: a project at level 2 applies this entry as a record only (it writes the row and the level), then applies entry 4; no "no" is offered any more.
- Owner choice: none (entry 4 asks).
- Done when: the profile has the `hard bans` row and `dev-kit-migrations pending` prints `none` (or lists only entries above 3).

## 4. Hard bans on main pass PC Service's check

- Added: dev-kit 0.1.82
- What: Every session a project starts runs in `bypassPermissions`, and PC Service starts no lead while main's committed `.claude/settings.json` lacks the hard-ban deny lines of `dev-kit:project-lead` "Hard bans". The lines must be there, whatever entry 3 recorded.
- How: Run `dev-kit-bans check <main checkout>`. Pass: write the profile row `| hard bans | present <date> |` in the `## project-lead` table, then record the level. Fail: fill the set as in "Hard bans" (the real data folders and the owner's database file in place of the placeholders, docker lines only where the owner runs containers; every Bash line with its PowerShell twin; at least one line the check counts; no push lines: a push to main is guarded by the push-approval hook) and send it to the Lead. The Lead shows the owner the exact lines; on his «так» the Lead writes them to `.claude/hard-bans.json` (`{"deny": [...]}`) in the main checkout and runs `dev-kit-bans add-approved <main checkout>` itself (Why: owner, 2026-11-21: he cannot type a `!` command in a lead's chat). No agent runs `dev-kit-bans add` or `undo`. The Manager never writes `.claude/hard-bans.json` or any ban. The Manager does not wait for it: it writes the row `| hard bans | added <date> |`, then records the level. The project's CLAUDE.md rules for editing rule text apply, and rule text is edited through `rules-kit:edit-rules`.
- Owner choice: «так» to the exact deny lines filled for this project (no «ні»: a project without the lines starts no sessions).
- Done when: `dev-kit-bans check <main checkout>` passes and the profile has the `hard bans` row.

## 5. Mark whether main deploys

- Added: dev-kit 0.1.192
- What: dev-kit's push-approval hook guards a push to main only in a project whose profile says main deploys (`dev-kit:project-lead`, "Hard bans"; `docs/features/push-to-main-after-the-owners-yes.md` in the plugin repo). The push deny lines no longer do it.
- How: Check whether a push to main puts the work on prod in this project (a deploy workflow on push to main, a host that builds from main, or the project's own docs saying so). Write the row `| main deploys | yes |` or `| main deploys | no |` in the profile's `## project-lead` table, then record the level. The project's CLAUDE.md rules for editing rule text apply, and rule text is edited through `rules-kit:edit-rules`.
- Owner choice: none
- Done when: the profile's `## project-lead` table has the `main deploys` row.

## 6. Ideas, one backlog queue and the current goal

- Added: dev-kit 0.1.195
- What: the docs standard (`dev-kit:documentation`, "Kinds of content") splits raw ideas from agreed work: `BACKLOG.md` (ideas not agreed) becomes `IDEAS.md`; a new `BACKLOG.md` is the one ordered queue of agreed tasks and defects, and feature, tech, epic and standard files lose their "Open" sections; `docs/product.md` gets a line `Поточна ціль:` the Lead orders the queue by. `dev-kit-check-docs` reports an "Open" section left in a doc as a warning.
- How: `git mv BACKLOG.md IDEAS.md` when the project has one (update its title and header text to say it holds ideas the owner has not agreed). Create `BACKLOG.md` with a `# Backlog` title, one line saying it is the ordered queue of agreed tasks and defects, and every unchecked item of every "## Open" section in `docs/epics`, `docs/features`, `docs/standards` and `docs/tech`, keeping each item's text and adding a link to the file it came from; then delete those sections. Keep the items in the order found: the Lead orders the queue afterwards. Add the line `Поточна ціль:` (empty value) right under the title of `docs/product.md`. Replace links and mentions of the old `BACKLOG.md` as the idea list (the docs index, `PROGRESS.md`, `CLAUDE.md`) with `IDEAS.md`. Then `dev-kit-check-docs` must report no error, and record the level. The project's CLAUDE.md rules for editing rule text apply, and rule text is edited through `rules-kit:edit-rules`.
- Owner choice: none (the Lead asks the owner for the goal afterwards, `dev-kit:project-lead`, "Backlog order and the current goal").
- Done when: no doc under `docs/` has an "## Open" section, `IDEAS.md` holds the former ideas, and `docs/product.md` has the `Поточна ціль:` line.
