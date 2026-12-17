# The printed picture caption breaks sentences oddly

Status: started 2026-12-17 by the Lead (defect, owner's ask via Zhratva «Discuss: Три картки в Перевірці»).

Owner's words: «Чому текст підпису скріна так дивно форматований»; on «Передати це Ліду ClaudeDevKit, щоб полагодив підпис?»: «Так, бо це фігня».

Facts from that session: the agent-kit hook plugins/agent-kit/hooks/picture-caption.py (after 6f1a30f, the readable screenshots build) breaks each caption line into rows of equal width in the middle of a sentence (balanced_rows), all centred and in one font; the <u> marks are stripped, so the description line does not differ from the title line. On a narrow picture (one list item, ~380 px) a sentence falls apart into many short rows. Example: C:/Users/korov/MyRepositories/Zhratva/.claude/worktrees/review-cards-review/.agent-env/review-shots/walk-1-cheese-item.png with a two-line caption.

What the owner wants: rows without breaks mid-sentence where it fits (a narrow picture gets a wider strip or smaller text before a sentence is cut), and the description (the <u> line) set apart from the title (another weight or style). Keep what he approved in plans/discuss-readable-shots.md, «Owner's approval», unless it contradicts this.

Success criterion: the example caption on a ~380 px picture and on a wide pair picture reads as whole lines with the description set apart (show both as pictures in the task file); hook tests green; agent-kit bumped with its release mark.
