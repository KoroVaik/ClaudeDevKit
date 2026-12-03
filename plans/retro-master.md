# Retro post-change check reads a `master` repo wrong

Status: started 2026-12-03 by L: ClaudeDevKit on its own (a defect that is not large). Job uses `master`, so its retro is affected.

Defect (`docs/features/fix-agent-problems-in-the-retro.md`, Open): the post-change check assumes the `main` branch,
else the current branch, so a `master` repo on a work branch is read wrong; `plugins/rules-kit/scripts/fixes.py` (`main_branch`).

## Success criterion

- `main_branch` finds the repo's default branch (for example `origin/HEAD`, else an existing `main` or `master`), never the current work branch.
- A test in `tools/tests/test_fixes.py` covers a `master` repo on a work branch; the suite passes.
- The defect leaves the Open list; rules-kit version bumped with its release mark.
