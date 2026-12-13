# Owner scripts written by a script language

BACKLOG item (defect): «A script language writing the file (`python -c "open(...)"`) is not refused, and such a file is not recorded.»
Feature: docs/features/clean-up-scripts-made-for-the-owner.md («Only the Write tool»).

Success criterion: a Bash or PowerShell command that writes a `.cmd` or `.bat` file on the desktop through a script
language (python -c, node -e, a heredoc piped to an interpreter) is refused like a shell write, with a test for each
form; reading or deleting such a file still passes.

## Spend

Spend: ~1% of the weekly limit, estimate; API: 0 USD

## Done

The hook `plugins/agent-kit/hooks/owner-scripts.py` now also refuses a shell command that runs a script language
(python, node, perl, ruby, php, deno, bun) with a write, copy or move call and a desktop `.cmd`/`.bat` path. Tests
cover python -c, a Path write_text, node -e, a heredoc to `python -`, shutil.copy; a python read and a python delete
still pass. agent-kit 0.2.3.
