# Review of new plugin ideas (2026-12-16)

Status: started 2026-12-16 by the Lead (IDEAS.md: more than 3 new entries, plugin-backlog.md: one Manager for the batch).

Scope: every IDEAS.md entry with no `Verdict` line (14 on 2026-12-16), except «Retro sees work rebuilt from scratch across sessions» (its own Manager). For each: check it against the current rules and code (follow rules-kit:edit-rules steps 1-2), write a `Verdict:` line with a recommendation, and build the ones that are simple and need no new owner decision (a rule that only follows a decision the owner already stated). An entry that needs the owner's yes on a new idea goes to the Lead as one yes/no question per idea (linked ideas as one).

Success criterion: no IDEAS.md entry without a Verdict; built ones removed from IDEAS.md, lint green, plugin versions bumped with release marks.

Spend: ~1% of the weekly limit, estimate; API: 0 USD

## Result (2026-12-16)

- Built (owner's yes already given in the entry): side work before the final message; no service text between tool
  calls; one example means one; tool check before offering an action; console scripts in UTF-8 (agent-kit rules);
  Discuss first reply with a picture and the session's own view on every idea (discovery-round, design-screen);
  closing question waits on a result or undiscussed work (discuss.md); question-reader flags a screen question
  with no picture (agent, callers, feature doc); two facts (facts-keeper); `mail send` prints the closing line with
  the computed time (manager skill points to it; test added).
- Moved: the move-ask defect to BACKLOG.md (cause: no owner-activity check on a task session's move, watch-servers.ps1).
- Verdict only: web-kit saved shot specs - Zhratva lands it itself (own kit exception); the Lead hands it over.
- Review: rule-reviewer findings 1-4 fixed. Versions: agent-kit 0.2.14, dev-kit 0.1.264, web-kit 0.4.20, routine.
