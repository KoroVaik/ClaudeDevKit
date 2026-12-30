# The install check tells no false missing path

BACKLOG.md item: «Defect: `tools/tests/test_no_addon.py` fails on main» (remove it there when done).

## What is known

- `tools/tests/test_no_addon.py` fails on main (4 failures, 2026-12-30): with an add-on plugin missing, `dev-kit-install-check` reports paths into that plugin (such as
  `plugins/pc-kit/scripts/resume-lib.ps1`, named in `claude-facts.md`) as not found, so its answer differs from the whole copy.
- The same check told the Lead at its start on 2026-12-30: «these cited names or paths do not resolve: dev-kit/claude-facts.md: path ~/.claude.json.lock not found». That file
  is a lock that exists only for moments, so the warning is false, and it asks to tell the owner. Fix it in the same task.

## Success criterion

- `test_no_addon.py` passes, for the right reason: a path into a plugin that is not installed is no fault of the installation; the test is not loosened to pass.
- A path that is really wrong (into an installed plugin or in the user's folder) is still reported, with a test.
- The check gives no output on this PC's present install, or only true findings.
- The full test run passes.

## State

Spend: none yet.
