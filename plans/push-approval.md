# Push to main after the owner's yes: approval hook, the Lead pushes itself

Status: started 2026-12-06 («M: Пуш у main після «так»»).

Source: BACKLOG.md entry «Push to main after the owner's yes: approval hook, the Lead pushes itself» (build it as written: points 1-3, its scope and its cheapest test). The owner approved it in Zhratva «Discuss: push-approval», 2026-12-06: C:/Users/korov/MyRepositories/Zhratva/plans/push-approval.md, section «Owner's approval» (read it; it is the agreed detail). Owner's words: «Херня правило. Ти просто маєш вимагати від мене чіткого апрува».

On done: remove the BACKLOG entry in your branch, bump dev-kit with its release mark.
Success: the entry's cheapest test passes (push to main without the file stopped, with a fresh file passes once, from a worktree stopped), tests green.

Also taken (L: ClaudeDevKit ВКАЗІВКА, 2026-12-06): BACKLOG entry «Lead reply-form hook message should ban the waiting line after a Stop-hook block»; NUDGE in `plugins/dev-kit/hooks/lead-reply-form.py` now bans a waiting or status line; unit test of the text.

Built: hook `plugins/dev-kit/hooks/push-approval.py` (scope: profile row `| main deploys | yes |`; approval file `dev-kit-push-approval.json` in the git common dir, written by `dev-kit-push-approve --words`), project-lead «Hard bans» names it and the Lead's question, migrations 3-4 drop push lines, feature doc `docs/features/push-to-main-after-the-owners-yes.md`, dev-kit 0.1.192.
Zhratva gets the `main deploys` row through new migration 5 (reviewer: without it the hook ran nowhere). Reviewer point kept as worded: a failed push still uses up the «так» (one «так», one push).
Spend: ~1% of the weekly limit, estimate; API: 0 USD.
