# dev-kit-app stop in a worktree must not stop the main checkout's app

Build the IDEAS.md entry «dev-kit-app stop in a worktree must not stop the main checkout's app» (read it in full in
`IDEAS.md`; owner approved the idea in L: Zhratva, 2026-12-13).

Owner's problem: the Lead's close step `dev-kit-app stop --project <Manager worktree>` killed the Zhratva main
checkout's Vite and ComfyUI, and the owner's phone copy of the app stopped opening.

First find the cause in code (the entry's cause is not checked): how `dev-kit-app` decides which processes a worktree
holds, and whether the Lead's setup step copies `.agent-env/` process records from main.

Success: a test that copies main's process records into a worktree, runs `dev-kit-app stop --project <worktree>`,
and shows main's processes untouched; the entry leaves IDEAS.md; version bumped and `releases.json` marked as the
repo's `.claude/dev-kit.md` says.

Cause (checked): `stop()` ran stop-app when no lock was held, and project-lead SKILL.md told the Lead to copy `.agent-env/`.
Fix: a linked worktree with no lock stops nothing; the setup step never copies process records. Test: `test_worktree_with_copied_records_leaves_main_app_running`.

Spend: ~1% of the weekly limit, estimate; API: 0 USD
