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

Done 2026-12-30, dev-kit 0.1.378. Task closed: this file can be deleted at the merge.

- Cause 1: `install_check.py` counted every path of dev-kit's own files as required, also one into an add-on that is not installed. Now such a plugin is passed over in
  dev-kit's files; the user's own rules naming it are still reported. A mistyped plugin name in dev-kit's files is caught by a new test in the repo.
- Cause 2: `~/.claude.json.lock` exists only for moments. Any `*.lock` path is now passed over, in the user's rules too.
- Wrong paths into an installed plugin or the user's folder are still reported (new tests). `test_no_addon.py` was not changed.
- Checks: `test_no_addon.py` passes, the full run passes (120 files), lint has 0 errors, the docs check has 0 errors; the check prints nothing on this PC.
- Not done: no independent review (small change).

Spend: <0.1% of the weekly limit, estimate; API: 0 USD.
