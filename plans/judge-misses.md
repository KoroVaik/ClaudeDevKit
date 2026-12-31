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

## Result (2026-12-31)

Spend: ~1% of the weekly limit, estimate (48 replay runs ~0.7%); API: 0 USD. Read only in the other projects; nothing written to the two talks or their folders (the replay ran on copies).
Times are local (UTC+1).

### The cause of each

| Flaw | Judge saw it | Shown to him | What the reports said |
|---|---|---|---|
| Arrow at the dinner (`31f08b56`) | on v3 (22:34), v4 (23:07), v5 (23:13) | v6 at 23:17, not judged | never named |
| Page cut on the right (`31f08b56`): the big photo ran off the edge on purpose | on v3, v4, v5 | v6, the same photo | never named as cut |
| Chart «По днях» (`8fff4eb6`) | on v3 (22:29), plainer: with no «найбільша сесія» | v4 at 22:32, not judged | not named; the report advised to colour the biggest session's share in the day bars, which became an unnamed legend |

- **Main cause:** the flaw was plain on the shots, and the judge saw it and did not name it. The brief hid nothing. No shot hid it.
- **Second cause, the chart:** a new part added after the last judgement, taken for a trifle. The rule on trifles (0.1.1, 23:02) came after that show (22:32) and did not say this.
- **His earlier word on the arrow:** none found in his typed messages of the Zhratva sessions since 2026-12-29; «так і не прибрав» is the first. So the judge was not deprived of it.
- **A script does not see these:** the page was not wider than the screen (the photo is clipped at the edge by design), and an arrow or an unclear chart is no measure. A check "was this version judged" would
  have stopped v6 and v4, but the arrow and the photo had passed the judge before. So no script.

### The fix (design-kit 0.1.2)

- `page-judge`: before the brief it goes over every part of a main shot. Unclear or floating, needless, or cut at the edge: must be fixed before showing; his silence about an earlier version is no agreement.
- `design-page`: a part added or given another meaning after the last judgement goes to a fresh judge.

### Replay

The same old shots, briefs cut back to that moment, no lessons file, `claude -p` with the agent's text as the system prompt, opus, medium. The runs did not know his remarks.

| Named as must-fix | Old text | A first new text | The final text |
|---|---|---|---|
| Photo cut, menu v6 | 0 of 4 | 1 of 3 (named in 3) | 4 of 4 |
| Arrow, menu v6 | 0 of 4 (once as minor) | 0 of 3 (named in 2) | 3 of 4 |
| Chart, monitor v4 | 2 of 4 (named in 3) | 1 of 3 (named in 2) | 4 of 4 |

- The old judge already names the chart on v4 in most runs: for it the second part of the fix, a judge for that version, is what helps.
- On the later versions (menu v7, monitor v6) no run named the three flaws, so it does not see them where they are not. It is stricter: a must-fix on the main menu shots in 3 of 4 runs (old 0 of 3), mostly
  «Купити» standing like a dinner action, which the old runs called minor; on the monitor page 3 of 4 (old 2 of 3). The day he called good («Поточний день непогано виглядає») passes in 3 of 4 in v7.
- **Not proved:** that it invents nothing on a page he approved. He approved none of these, and the one approved page («Проєкти») has no brief: with a brief written for the test both texts failed it for questions
  it was never meant to answer, so that control is void. The edge rule comes from his own remark, so its 4 of 4 shows that the text works, not that it finds a new kind of flaw.

### Cost

A judge run is ~0.015% of the weekly limit (estimate) and 30-60 s, the same with both texts. One more run only when a part was added after the last judgement; the stricter text may use up a redraw more
often, inside the same cap of two.
