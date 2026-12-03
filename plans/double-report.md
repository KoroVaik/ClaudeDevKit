# A Manager report that errors but was delivered reaches the Lead twice

Status: started 2026-12-03 by L: ClaudeDevKit on its own (a defect that is not large: `dev-kit:project-lead`, "The Lead's own questions include its proposals").

Defect (`docs/features/lead-keeps-running.md`, Open): a send to the Lead that errors but was delivered may reach it
twice, since the sender retries; `plugins/dev-kit/skills/manager/SKILL.md`, "A task from the project lead" (the retry
rule around line 73).

## Success criterion

- The cause is checked (how a send can error yet be delivered; `plugins/dev-kit/claude-facts.md` if it says).
- A retried report is never handled twice by the Lead: for example the Manager marks each report with an id that the Lead
  handles once (as the Pult watcher's `[EVT-<id>]`), or the retry first checks delivery. Pick the cheapest that holds.
- Rule text changes go through `rules-kit:edit-rules`; a test if code changes; the defect leaves the Open list; plugin
  version bumped with its release mark.

## Findings

- Origin: a reviewer doubt in the restart-notice plan (commit 0fa9b7d), a hypothesis; no observed double report.
- Scan (investigator, sonnet, 2026-12-03): 3591 transcripts of the last 21 days, 2461 `SendMessage` calls, 29 failed
  (`success:false` in the result; `is_error` never set). Kinds: "No agent named ... is reachable" 11; "N agents are named
  X, re-send with the ref" 5; "Not delivered to Claude Desktop session ...: session not found (delivery: undelivered)" 4;
  ENOINBOX "refusing to send" 3; HTTP 409 "not active" 2; "needs a one-time confirm before this send" 1. All are
  refusals before delivery; none was seen delivered (one unsure text match, likely a copy). No timeout kind seen.
- So the cause is not confirmed: an errored-but-delivered send was never seen. The cheap guard still closes the risk:
  the Lead handles a word-for-word repeat of a message it already handled from that session once.

## Done (Lead's yes 2026-12-03)

- `plugins/dev-kit/skills/project-lead/SKILL.md`, the bullet "A message to a stopped session fails at the sender":
  add that a repeat of an already handled message from the same session is such a retry, handled once, no reply.
- `plugins/dev-kit/skills/manager/SKILL.md` retry bullet: a short pointer to it.
- `plugins/dev-kit/claude-facts.md` (via `dev-kit:facts-keeper`): failed sends are refusals before delivery.
- `docs/features/lead-keeps-running.md`: defect leaves Open; rule line updated.

- Reviewer (rule-reviewer, sonnet): the first wording dropped any old repeat, so a second ЧЕКАЮ or ПРОДОВЖУЮ would be
  lost; fixed to "repeats the last message from that session within 5 minutes" (the retry window).
- dev-kit 0.1.168, routine. Lint clean.

Spend: ~2% of the weekly limit, estimate; API: 0 USD
