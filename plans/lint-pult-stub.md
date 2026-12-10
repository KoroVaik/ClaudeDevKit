# Defect: the untracked plugins/pult stub breaks commits in the main checkout

Status: done 2026-12-10.

## What happens

`plugins/pult/` (untracked: hooks/owner-scripts.py, scripts/) is the stub kept at the old path after the merge of
plugins/pult into plugins/pc-kit (2026-12-05, dev-kit:project-lead «Acceptance and merge», stub rule): sessions started
before that release still call its hook path (2026-12-10: «Retro: korov», started 2026-11-29, still listed). In the main
checkout `python -X utf8 tools/lint.py` (the pre-commit check) fails on it: «plugins/pult: folder is not referenced by any
marketplace entry», «rules-subscription.md not found». So sessions of other projects that add an IDEAS.md entry in the main
checkout cannot commit it; twice this week the entry was left staged (L: Job, 2026-12-09 and 2026-12-10).

## Success criterion

Lint (and the pre-commit check) passes in a checkout that has such an untracked stub folder, while a real, tracked plugin
folder missing from the marketplace still fails. Test marked Bug. Do not delete the stub. Also say in the done report
whether the stub can go now (no session started before 2026-12-05 that loads pult), with the check.

## Spend line

Subscription only; API 0 USD.

## Result

- `tools/lint.py` `plugin_dirs`: in a git checkout, a `plugins/` folder with no tracked file is skipped (all lint checks
  that walk plugin folders). Outside git (test fixtures) every folder counts, as before. No plugin changed, no bump.
- Test (Bug): `test_untracked_stub_folder_is_skipped_in_git_checkout` - untracked stub skipped, tracked stray still
  fails. `test_lint` 135 OK. Lint run on the main checkout with the new code: 0 errors, no pult finding.
- Stub can go? No: `claude agents --json` (2026-12-10) still lists «Retro: korov», started 2026-11-29 (before the
  2026-12-05 merge). Remove the stub once that session is gone.
