# Ideas batch 2026-12-11

Owner's words: none in this chat; each entry in IDEAS.md carries the owner's words and status.

Entries (IDEAS.md, no `Verdict:` line yet):
1. The owner's own request is the yes; a mockup of it carries no «робимо?» (approved idea).
2. Never promise a message «will arrive later» without checking the receiver runs (approved idea).
3. Retire a replaced or crashed Manager from the owner's list (approved idea).
4. Designer misses differences in scale and spacing between a built screen and its board (not yet approved: find the cause, run the cheapest test, then ask the Lead).
5. Evidence an entry cites is copied into the repo, never linked from a temp folder (approved idea; open points: where copies live, run folders).

Success: each approved entry is applied through `rules-kit:edit-rules`, plugin versions bumped with release marks, lint passes, each entry removed from IDEAS.md in the same commit; entry 4 gets a checked cause and a Verdict, or a question to the Lead.

## Status
- started 2026-12-11
- entry 4: investigator found likely cause designer.md:76 ("sizes ... left open are not compared"); A/B rerun with and without a relative-spacing line running
- read-set sweep for entries 1,2,3,5 running (rule-reviewer)
- Spend: ~1% of the weekly limit, estimate; API: 0 USD
- entry 4 A/B (sonnet, image only, no spec): without the line the gap was noted as a minor item among many; with the line it led the report with measured ratios and the scale mismatch, and blocked "matched". Original miss likely came from a brief with spec/known differences plus designer.md:76. Proposed: replace the last sentence of designer.md:76 with the relative spacing/scale line.
- entries 1,2,3,5 applied (global CLAUDE.md, messages.md, project-lead, documentation, manager, maintain-project-docs, design-screen); reviewer findings fixed; lint and tests pass; dev-kit 0.1.224, web-kit 0.4.17
- entry 4: ПИТАННЯ sent to the Lead, waiting
- entry 4 applied after the owner's «так» (designer.md relative spacing/scale, «unsure» verdict); all five entries done
- open: ideas-evidence/designer-scale-spacing is no longer linked; deleting tracked files needs the Lead's yes
- tests: 2 pre-existing wake-test failures (BACKLOG defect added), unrelated to this change
- Spend: ~2% of the weekly limit, estimate; API: 0 USD
## Status
- done 2026-12-11
