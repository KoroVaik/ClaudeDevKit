# Retro tasks: dev-kit

Status: done 2026-12-18 (dev-kit 0.1.281), awaits merge; started 2026-12-18 by the Lead from the task lines and the unbuilt lines of the retro (Retro: ClaudeDevKit, 2026-12-18); no owner ask.

For each line: first check whether it is already built (the code, the plugin's releases.json, `rules-kit list`); if it is, only tie the item to the commit that built it, else build it with a test. Each line ends with its item key: pass it to `rules-kit change --item <key> --set <set>` and add the trailer line `Retro-Item: <set>/<key>` to each commit that builds it. An item that should not be built gets its reason here and in the final report.

New:
- review the structure of dev-kit scripts/sessions.py, a weak code spot (ClaudeDevKit/sessions-py-weak-spot): small safe splits only, behaviour unchanged
- add owner_correction and needless_message to records/kinds.py, their data is lost now (dev-kit/message-finds-kind-refused); BACKLOG defect, remove it there
- handoff save refuses an id with no live session, now the compact silently does not run (dev-kit/handoff-save-dead-id); BACKLOG defect, remove it there
- BACKLOG defect with no item: the docs check refuses a commit in a fresh worktree for missing gitignored paths
Not built earlier (7+ days):
- delete the pointer-line form «Приймаєш мою пораду?» of the Lead messages (dev-kit/lead-message-form)
- a hook or flag against ЧЕКАЮ about the Manager's own test run (dev-kit/manager-wait-ping-own-test)
- hooks/narrow-agents.py lets the built-in web-fetch agent pass (dev-kit/narrow-agents-blocks-web-fetch)
- a scheduled session cannot send mail to its Lead (dev-kit/scheduled-session-cannot-mail-order)
- a hook arms the one-shot self-push reminder instead of the CronCreate instruction (dev-kit/self-push-timer-costs-calls)
- in a Discuss talk, after the owner says he does not understand, the next answer is one worked example (dev-kit/unexplained-term-in-discuss)

Success criterion: every line above is built, tied to its commit, or has a reason not to; tests and lint green; each touched plugin bumped once with its release mark.

Result:
- Built: message-finds-kind-refused; handoff-save-dead-id (a cut id is refused too); docs-check-fresh-worktree (the item key found in `rules-kit list`); unexplained-term-in-discuss (`dev-kit:discovery-round`, step 4); sessions-py-weak-spot (readers moved unchanged to `session_transcripts.py` and `release_marks.py`).
- Already built, tied with `rules-kit change`: lead-message-form f074a33, manager-wait-ping-own-test 1cda466, narrow-agents-blocks-web-fetch a888630, scheduled-session-cannot-mail-order 2e89bcf, self-push-timer-costs-calls 42bb740.
- Checks: full test run before the review fixes, then the docs check, sessions and watcher move tests again after them; lint; a code and a rule review.
- Spend: ~0.3% of the weekly limit, estimate; API: 0 USD
