# The session prefix «Do:» in place of «Interaction:»

## The owner's words (2026-12-31)

- «Що можеш запропонувати, щоб зробити назви сесій interaction коротшими, тобто цей префікс якось зменшити?»
- To «Називати нові такі сесії «Do: ...»?»: «Окей, нехай do буде.»

## What to do

- New sessions of this kind are titled `Do: <що робимо>`. The kind itself, its rules and its flow do not change.
- The old prefix `Interaction:` stays recognised everywhere a title is matched, as the other old prefixes are (`LEGACY_*` in `plugins/dev-kit/scripts/session_titles.py`
  and its copy in `plugins/rules-kit/scripts/session_titles.py`): such a session is live now («Interaction: Розробка додавання точок» in Prishch), and past records hold the old titles.
- Places seen by `git grep -n "Interaction"`: dev-kit (skills, `messages.md`, scripts, hooks), pc-kit (`pc_memory.py`, `autostart-lib.ps1`, `watch-servers.ps1`, rules, README), rules-kit
  scripts, spend-kit (`signals.py`, `spend.py`), `docs/`, `tools/tests/`. Find the rest yourself, also words with no colon and other plugins. Past entries of `releases.json`, findings and old plans stay as they were.
- The rule text goes through `rules-kit:edit-rules`. The file `interaction.md` keeps its name.
- A session prefix changes, so the dev-kit release is marked `"clean": true` (`.claude/dev-kit.md`).
- The owner's global rules (`C:/Users/korov/.claude/`) and the other projects' rules: list any place that names the old prefix for the Lead, do not edit them.

## Success criterion

- A title `Do: X` and a title `Interaction: X`, each with and without a mark such as `(1!) `, are treated the same by every script that matches titles: a test shows it for each plugin.
- No live rule or doc still tells an agent to name a new session `Interaction:`.

## Result

- Rule text, docs and every script that matches titles take «Do:»; «Interaction:» counts the same. `tools/tests/test_do_prefix.py` checks both, with and without marks, in dev-kit, rules-kit, spend-kit and pc-kit (Python and the watcher's pattern).
- Marks before a title were not dropped in the retro, the re-ask signs, the memory rank and the watcher's talk pattern: now they are.
- The rule edit is approved by `rules-kit:approver`. After the merge the Lead runs `rules-kit change` (step 7 of `rules-kit:edit-rules`).
- The owner's global rules and docs do not name the old prefix (only past entries of `rules-kit/notes.md` do). Other projects: only Prishch, `PROGRESS.md:44` («an «Interaction:» session» still to come), and the live chat's name in `plans/live-points.md` and `plans/pimple-web-game.md`.

## Spend

Spend: ~0.1% of the weekly limit, estimate; API: 0 USD
