# The page judge passes flaws the owner sees at once

Task of «M: Перевірка макетів пропускає вади». Feature: [Design a page in any session](../docs/features/design-a-page-in-any-session.md). Code: `plugins/design-kit` (skill `design-page`, agents
`page-judge`, `page-drawer`). Facts: [checks-by-records.md](checks-by-records.md), «The design-kit rounds (2026-12-30)».

In both first rounds the owner found an obvious flaw after the check had passed the page: an arrow he had already asked to remove and a page cut on the right (`31f08b56`); a floating plate
with a graph that nobody can read (`8fff4eb6`, where dev-kit helpers stood in for the kit's own).

1. For each of the three: which version did the judge see, which one was shown to him, what did its report say, was the flaw visible on the shots it got, was it given his earlier words? The cause: an
   edit shown with no new judgement, a shot that hid the flaw, a judge that saw and did not name it, or a brief that left it out.
2. The smallest fix of the main cause: a check by script where one can see it (a page wider than the screen, a version shown that was never judged) before more text in the agent files.
   A rule edit goes through the approver of the edit-rules slot.
3. Replay: the judge with the fix on the same old shots, a few times each, names the flaws; on a good page it invents none.

Limits: read only in the other projects; the two talks are still open, write nothing to them and touch none of their files. The final version of each page is his to judge. How many judge
runs a page takes should not grow without need: name the cost.

Success: a cause with its record for each of the three, and a fix whose replay names them, or a plain word that the replay does not prove one.
