# A Stop hook that checks a reply's length

Status: owner said yes 2026-12-07 («Так» to «Запустити нову сесію «M: Перевірка довжини відповідей»?»).

Source: BACKLOG.md entry «A Stop hook that checks a reply's length» (2026-12-06).
What: a Stop hook in dev-kit (for «Discuss:» sessions, or all sessions the owner talks with) that checks a reply's length against the caps of the owner's global CLAUDE.md, section «Chat replies», before the reply is sent, and asks the session to cut it.
Why: the Zhratva retro of 2026-12-06 found replies of «Discuss:» sessions repeatedly longer than the caps; a rule alone is ignored.
Cheapest test: replay a few long «Discuss:» replies from Zhratva transcripts against the hook's check and see whether it flags them, and that normal short replies pass.

Scope: do not edit BACKLOG.md (another Manager is renaming it; the Lead removes the entry after the merge).

Success: the hook flags the replayed long replies, passes short ones, and the plugin's tests and lint pass.
