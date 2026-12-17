# The printed picture caption breaks sentences oddly

Status: started 2026-12-17 by the Lead (defect, owner's ask via Zhratva «Discuss: Три картки в Перевірці»).

Owner's words: «Чому текст підпису скріна так дивно форматований»; on «Передати це Ліду ClaudeDevKit, щоб полагодив підпис?»: «Так, бо це фігня».

Facts from that session: the agent-kit hook plugins/agent-kit/hooks/picture-caption.py (after 6f1a30f, the readable screenshots build) breaks each caption line into rows of equal width in the middle of a sentence (balanced_rows), all centred and in one font; the <u> marks are stripped, so the description line does not differ from the title line. On a narrow picture (one list item, ~380 px) a sentence falls apart into many short rows. Example: C:/Users/korov/MyRepositories/Zhratva/.claude/worktrees/review-cards-review/.agent-env/review-shots/walk-1-cheese-item.png with a two-line caption.

What the owner wants: rows without breaks mid-sentence where it fits (a narrow picture gets a wider strip or smaller text before a sentence is cut), and the description (the <u> line) set apart from the title (another weight or style). Keep what he approved in plans/discuss-readable-shots.md, «Owner's approval», unless it contradicts this.

Success criterion: the example caption on a ~380 px picture and on a wide pair picture reads as whole lines with the description set apart (show both as pictures in the task file); hook tests green; agent-kit bumped with its release mark.

## Fix (2026-12-17)

Cause: `balanced_rows` cut every line that did not fit into rows of equal width wherever a word fell, and `caption_lines` dropped the `<u>` mark. Fix in agent-kit 0.2.20 (`hooks/picture-caption.py`): rows break only between phrases (after `.!?;:`, after a spaced dash, before a bracket); when a phrase still does not fit, the text shrinks to its floor (a pair's label size, else 0.8x), then a picture under 640 px gets a 640 px white strip, and only then a phrase breaks between words. The title is bold black, the `<u>` description italic grey with a small gap above. The pair rules of `discuss-readable-shots.md` stay (size between the label and 1.25x, centred, padding).

Pictures (the example caption): [narrow, 380 px](caption-wrap/narrow.png) - rows «...перевірки:» / «назва, ціна...» / description in two phrase rows; [wide pair](caption-wrap/pair.png) - one row each. A helper checked both: no cut or overlapping text. Test: `plugins/agent-kit/tests/test_picture_caption.py` passes.

Spend: subscription only, API 0 USD.
