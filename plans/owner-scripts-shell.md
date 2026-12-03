# A `.cmd` for the owner written by a shell command is not guarded

Status: started 2026-12-03 by L: ClaudeDevKit on its own (a defect that is not large).

Defect (`docs/features/clean-up-scripts-made-for-the-owner.md`, Open): a `.cmd` written by a shell command, not the
Write tool, is neither guarded nor recorded; `plugins/pult/hooks/owner-scripts.py`.

## Success criterion

- A Bash or PowerShell command that writes a `.cmd` into the owner's desktop folder `Claude` is caught the same way
  as a Write (refused with a pointer to the Write tool, or guarded and recorded; pick the cheaper that holds).
- A test in `tools/tests/test_owner_scripts.py` covers it; the suite passes.
- The defect leaves the Open list; pult version bumped with its release mark.
