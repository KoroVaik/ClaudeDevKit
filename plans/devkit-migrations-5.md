# dev-kit migrations for ClaudeDevKit: entry 5

Status: done 2026-12-06. Entry 5: main deploys = no (CI only on push; plugins load in place from the local repo folder). Spend: ~0.5% of the weekly limit, estimate; API: 0 USD

Apply the entries in order from plugins/dev-kit/migrations.md: entry 5 («Mark whether main deploys»). For each, follow its How under this project's rules, check its Done when, then run `dev-kit-migrations record <n>` in the worktree. An entry with an Owner choice goes to the Lead as a question first.
Success: `dev-kit-migrations pending` prints none in the worktree.
