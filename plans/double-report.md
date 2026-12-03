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
