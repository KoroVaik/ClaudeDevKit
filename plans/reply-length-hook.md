# A Stop hook that checks a reply's length

Status: owner said yes 2026-12-07 («Так» to «Запустити нову сесію «M: Перевірка довжини відповідей»?»).

Source: BACKLOG.md entry «A Stop hook that checks a reply's length» (2026-12-06).
What: a Stop hook in dev-kit (for «Discuss:» sessions, or all sessions the owner talks with) that checks a reply's length against the caps of the owner's global CLAUDE.md, section «Chat replies», before the reply is sent, and asks the session to cut it.
Why: the Zhratva retro of 2026-12-06 found replies of «Discuss:» sessions repeatedly longer than the caps; a rule alone is ignored.
Cheapest test: replay a few long «Discuss:» replies from Zhratva transcripts against the hook's check and see whether it flags them, and that normal short replies pass.

Scope: do not edit BACKLOG.md (another Manager is renaming it; the Lead removes the entry after the merge).

Success: the hook flags the replayed long replies, passes short ones, and the plugin's tests and lint pass.

## Result (2026-12-07)

- The hook already existed (`plugins/dev-kit/hooks/word-caps.py`, since dev-kit 0.1.170; a note at the next prompt since 0.1.179). Replay of 563 Zhratva «Discuss:» replies: it flagged per-line misses, but the longest replies (100-160 words) passed, since each line kept its cap.
- Added whole-reply caps: at most 5 list items and 5 sentences outside lists, per `### ` block, «Відкриті питання» not counted. Replay: 7 more replies flagged, all real breaches (6-10 sentences of prose, a 10-item list); the remaining long unflagged ones keep every cap.
- Not changed: blocking the turn before the reply shows. Claude Code shows the text before the Stop hook runs, and the block was removed in 0.1.179 because it made agents write filler (`docs/features/keep-replies-within-the-word-caps.md`).
- dev-kit 0.1.195 (routine).

Spend: ~0.1% of the weekly limit, estimate; API: 0 USD
