# Rules-org leftovers: how plugins find each other (spec for the helpers)

Rule (owner, 2026-12-08, plans/rules-org-talk.md): between plugins a link goes only from an add-on to the base it
depends on (rules-kit, spend-kit, pc-kit, web-kit, unity-kit -> dev-kit; dev-kit and every plugin -> agent-kit is fine).
dev-kit names no add-on; an add-on names no other add-on. Where one needs another's behaviour, it finds it by slot.
Inside one plugin links go both ways. `tools/` and repo `docs/`, `plans/` are repo-level and may name any plugin.
Old release notes (`releases.json`, `migrations.md` history lines already applied) stay as they are.

## The mechanism

1. Each add-on's `slots.md` table gets two more columns: `| Slot | Skill | Command | Data |`.
   - Command: the plugin-relative path of the script that runs the plugin's command for that slot, in backticks
     (`scripts/retro.py`), or `-`.
   - Data: the folder name of its state under `~/.claude/` (`rules-kit`), or `-`.
   - rules-kit: edit-rules `-`/`-`... retro `scripts/retro.py` / `rules-kit`.
     spend-kit: paid-api `scripts/spend.py` / `spend-kit`.
     pc-kit gets a new `slots.md` filling a new core slot `watcher` (Skill `-` allowed; Command `-`; Data `pc-kit`).
   - Core `plugins/dev-kit/slots.md` gains the row `watcher | Keep the owner's sessions and servers running: start and
     restart leads, wake sessions, log the servers` and one line saying an add-on's table may carry Command and Data.
2. dev-kit gets `plugins/dev-kit/scripts/slot_plugin.py` (the one lookup, replaces `rules_kit_client.py` and
   `spend_client.py`; their callers move to it):
   - `folder(slot) -> Path|None`: the sibling plugin folder whose `slots.md` fills `slot` (repo layout
     `plugins/*`, cache layout `<marketplace>/<plugin>/<newest version>`), dev-kit itself skipped.
   - `command(slot) -> argv|None`: env `DEV_KIT_SLOT_<SLOT>_BIN` (slot upper-case, `-` -> `_`) holding a script path,
     else `[sys.executable, "-X", "utf8", <folder>/<Command>]`; None when none.
   - `run(slot, args, timeout) -> CompletedProcess|None` as the old clients' run.
   - `data_dir(slot, home=None) -> Path|None`: `~/.claude/<Data>`; env override `DEV_KIT_SLOT_<SLOT>_DATA`.
     Old env names (RULES_KIT_BIN, SPEND_KIT_BIN, RULES_KIT_DIR) are still read as a fallback so running setups keep
     working, but only in one place: a dict in slot_plugin.py marked "old names, kept for running setups".
     That dict is the only place dev-kit code may still spell an add-on name, with that note.
   - The bin commands (`bin/rules-kit`, `bin/spend-kit`, ...) and hooks keep their paths and names.
3. An add-on that needs another add-on (rules-kit -> paid-api; spend-kit -> retro's agent types) keeps its own copy of
   this lookup (`plugins/<addon>/scripts/slot_plugin.py`, docstring: "copy of dev-kit's scripts/slot_plugin.py, keep
   equal"; a test in `tools/tests` compares the copies) and calls by slot.
4. Code that only shares copied text between two add-ons (spend-kit signals.py copies of rules-kit patterns): the
   "keep equal" note names no plugin ("the retro slot's plugin keeps the same pattern"); the test in `tools/tests`
   that compares them stays and names both.
5. Data that names another plugin's agent types (spend-kit experiments.py lists `rules-kit:rule-reviewer`, ...): each
   plugin declares its own experiment entries in its own file `experiments.json` at its root, spend-kit reads those
   of every sibling plugin (dev-kit's entries move to `plugins/dev-kit/experiments.json`, rules-kit's to
   `plugins/rules-kit/experiments.json`); spend-kit's behaviour stays the same.
6. Comments and docstrings: neutral words: "the retro slot's plugin", "the paid-api slot's plugin", "the watcher
   (the watcher slot's plugin)", "the plugins a project enables". Never a path into another add-on.

## Checks

`python -I -X utf8 tools/lint.py` (0 errors) and `python -I -X utf8 -m unittest discover tools/tests` (all OK; narrow
to the affected test files while working, each run under 170 s). Success: the greps below print nothing outside the
allowed places (the old-names dict, releases.json, migrations history, tools/tests):
- `grep -rnE "rules-kit|spend-kit|pc-kit|web-kit|unity-kit|rules_kit|spend_kit" plugins/dev-kit --include=*.py`
- `grep -rnE "spend-kit|spend_kit" plugins/rules-kit`, `grep -rnE "rules-kit|rules_kit" plugins/spend-kit`,
  `grep -rnE "web-kit|unity-kit" plugins/pc-kit`
