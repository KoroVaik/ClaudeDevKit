# A new form of picture captions

## The approved item (moved from BACKLOG.md)

A new form of picture captions in agent-kit, approved by the owner on 2026-12-27 (session «Discuss: Технічна співбесіда Google», project Job):
one line in square brackets and italic, `*[Два комутатори з'єднані кабелем через port 49]*`, with no number and no word such as «Рисунок». A number
stands in it only when the owner has to choose between several pictures of one set.
Why: a numbered caption («2. Два комутатори ...») above a lesson text read as the number of a new task; italic alone was hard to notice, so the
brackets.
To change: the caption rule in `plugins/agent-kit/rules.md` («Every picture has a caption of one line: its number, ...») and its example label
`caption_example` in `plugins/agent-kit/values.json` and in the owner's `C:/Users/korov/.claude/agent-kit.json`, which holds its own example;
`plugins/agent-kit/hooks/picture-caption.py`, whose refusal text asks for a number and which prints the asterisks of `*...*` on the picture as they
are: it must take them off and print the line in italic; its test `plugins/agent-kit/tests/test_picture_caption.py`; the descriptions of the
caption in `docs/tech/hooks.md` («Picture caption») and in the feature below.
Checked 2026-12-27 in the Claude app on his Android phone: `*text*` in the `caption` of `SendUserFile` shows in italic above the picture;
`<u>text</u>` shows with its tags.
[One look for service lines](docs/features/one-look-for-service-lines.md)

## Success criterion

- A picture sent with the new form shows its line in square brackets and italic, both above the picture in the chat and on the picture, with no asterisks printed and no number.
- A set the owner chooses from still has a number in each caption, and his «2» answers by it.
- Every place that words the old form follows the new one (rules, both example labels, the hook's refusal text, tests, docs, other plugins' skills that quote a caption). A form a
  skill names as its own stays.
- The hook still refuses a picture with no caption or with a sign it cannot print.

## State

Built in b0928e41 (agent-kit 0.2.75, web-kit 0.4.42): the rule, both example labels, the hook, word-caps' caption match, tests, docs, web-kit's caption lines.
A helper read two stamped pictures: italic, brackets kept, no asterisks. Two review findings (asterisks inside a caption, numbers of a choice inside an item) are fixed.
- The owner's `C:/Users/korov/.claude/agent-kit.json` is edited (`caption_example`) but not committed: that folder's `.gitignore` ignores the file and it was never tracked. Not force-added.
- Not seen yet: a real send with the new form through the released hook, on the owner's phone.

Spend: <0.1% of the weekly limit, estimate; API: 0 USD
