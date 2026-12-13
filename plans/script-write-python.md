# Owner scripts written by a script language

BACKLOG item (defect): «A script language writing the file (`python -c "open(...)"`) is not refused, and such a file is not recorded.»
Feature: docs/features/clean-up-scripts-made-for-the-owner.md («Only the Write tool»).

Success criterion: a Bash or PowerShell command that writes a `.cmd` or `.bat` file on the desktop through a script
language (python -c, node -e, a heredoc piped to an interpreter) is refused like a shell write, with a test for each
form; reading or deleting such a file still passes.

## Spend

(Manager keeps the spend line here.)
