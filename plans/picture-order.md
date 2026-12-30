# A picture stands right under the text it belongs to

## The idea (moved from IDEAS.md)

What: in a reply with pictures the order is text, then its picture (`SendUserFile`), then the last short text with the question and the count line; today the common rules lead to all pictures first and all text after them. Places in agent-kit's `rules.md`: "Answering" ("the answer is the turn's last text message", "a picture replaces the text written just before it in the phone app", the conclusion under a set of pictures) and "Reply style"; the owner leaves it to this project how to implement it properly. In `plugins/dev-kit/claude-facts.md` two entries say the opposite of what was seen and need a re-check: "Text written between tool calls does not show in the phone app chat of a Remote Control session" and "Text before a tool call may show on the phone as one short auto-generated summary line"; also "A `SendUserFile` caption never shows in the phone app" (the caption showed in italic).
Why: owner, 2026-12-27 (a lesson session of the project Job, background session over Remote Control, Claude Code 2.1.358): «взагалі шикарно», «це в рази зручніше читати», «напиши коло DevKit проєкту цю замітку, щоб він її потім організував, як правильно заімплементити»; earlier in the day a picture sent above the text made the next task seem to begin before the verdict on the last one. Seen once on his Android phone (his screenshot, not stored here: the repository is public): the full text above, a grey line «Передано 09.png», the caption, the picture, the last text. The picture's preview in the chat is a square cut from its middle, so the left and right edges of a wide picture are cut off until it is opened. The Job project's own lesson rules already use the new order (`.claude/skills/learning/SKILL.md` step 3, "Pictures").
Cheapest test: in a session he watches on the phone send a text, a picture, a text, a second picture and a last text in one turn; he says whether every text stands in full. (Two pictures with a text between them are not tested yet.)
Verdict (2026-12-30): build, but only after one live test on his phone. The two sources disagree: the controlled test of 2026-12-16 saw the text before a picture vanish, his screenshot of 2026-12-27 shows it in full. If every text stands, change the order in "Answering" and re-check the three facts entries; if one vanishes, keep today's order, since a lost text costs more than an awkward order.

Owner, 2026-12-30, asked whether to send a trial to his phone, since the text before a picture may vanish there: «начебто норм відображається зараз уже». So no trial: the text
before a picture shows. His own request of 2026-12-27 above is the yes to build.

## What to build

- agent-kit's rules ("Answering", "Reply style" and what depends on them): in a reply with pictures the order is text, its picture, the next text, its picture, and last the short text
  with the question and the count line. The conclusion under a set that is compared as one stays under the set.
- What each rule there was for must still hold: the answer is not lost when an app folds text written before a tool call. Say in the plan how (for example the last text stands alone).
- The hooks that judge the turn's last text or refuse text between tool calls (word-caps, step notes, the lead's reply form, the count line) must not punish the new order.
- The three facts entries named above are re-checked through `dev-kit:facts-keeper` with his words of 2026-12-30 as the newest observation.

## Success criterion

- A sample turn (text, picture, text, picture, last text) passes every Stop hook and gets no step-note reminder.
- The rules hold no sentence that still sends all pictures first.
- After the release the owner sees it at the next real pictures: a «Check live» item in BACKLOG.md.

## Finding, 2026-12-30

The loss is in Claude Code's record, not in the phone app: a longer text written after a tool call and before the next one is replaced by a hidden block and reaches no app.
Tests, headless Opus 5.6: the turn's first text (270 characters) kept 3 of 3; after a tool call 8 of 8 kept up to 106 characters, 16 of 16 lost from 125 (Ukrainian).
In the lesson of 2026-12-27 twelve explanations over pictures were lost this way. So the order is built with a limit: a text over a picture is the first thing of the turn or one line
of at most 90 characters; the rest stands in the last text, which makes sense alone (this keeps the answer from being lost).

Left to the Lead: `$LeadQuietLine` in `plugins/pc-kit/scripts/watch-servers.ps1` (the other Manager's file) allows a Lead only a launch or restart line between calls;
it does not name the line over a picture. The Job project's lesson rule (one picture a turn) is stricter and still holds.

## State

Built: rules, both hooks, facts, docs, tests; reviewed by the rule reviewer, its findings fixed. Full test run OK (120 files) before the last merge of main; after it the two changed test files and the lint.
Spend: ~0.2% of the weekly limit, estimate; API: 0 USD
