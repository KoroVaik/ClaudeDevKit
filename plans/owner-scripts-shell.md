# A `.cmd` for the owner written by a shell command is not guarded

Status: done 2026-12-03 (pult 0.1.51).

Spend: <0.1% of the weekly limit, estimate; API: 0 USD

Defect (`docs/features/clean-up-scripts-made-for-the-owner.md`, Open): a `.cmd` written by a shell command, not the
Write tool, is neither guarded nor recorded; `plugins/pult/hooks/owner-scripts.py`.

## Success criterion

- A Bash or PowerShell command that writes a `.cmd` into the owner's desktop folder `Claude` is caught the same way
  as a Write (refused with a pointer to the Write tool, or guarded and recorded; pick the cheaper that holds).
- A test in `tools/tests/test_owner_scripts.py` covers it; the suite passes.
- The defect leaves the Open list; pult version bumped with its release mark.

## Result

- Chose refusing over guarding and recording: no shell parsing of where the file lands, and the owner's rule already
  says the Write tool.
- `pre` now also runs on Bash and PowerShell (`hooks.json` matcher `Write|Bash|PowerShell`). It denies a command that
  has a desktop `.cmd`/`.bat` path and either a redirect into it or a writing command (`Set-Content`, `Out-File`,
  `cp`, `mv`, `tee`, ...). `rm`, `Remove-Item`, `cat` of such a file pass.
- Not covered: a script language writing the file (`python -c "open(...)"`); such a file is simply not recorded.
- Tests: two new cases in `tools/tests/test_owner_scripts.py` (5 refused spellings, 6 passing commands).
