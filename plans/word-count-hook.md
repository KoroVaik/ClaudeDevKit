# A Stop hook counts the words of report items and reply sentences

Source: retro of ClaudeDevKit, 2026-12-03 (item talk-long-item), task line:
«Stop-хук, що рахує слова пунктів списку і речення відповіді (CLAUDE.md:128 і :105), потім прибрати рядок "Count the words"».

## Goal
The owner's global rules (local file C:/Users/korov/.claude/CLAUDE.md, «Chat replies») cap report list items and
verdict sentences at 15 words. Agents keep breaking it. A Stop hook checks the final reply and refuses a reply
whose list items or sentences pass the cap, so the rule line «Count the words of every item and question before
sending; cut the excess.» can go.

## Success criterion
1. A reply with a list item over 15 words is refused by the hook with a short reason; a reply within caps passes.
2. Exceptions the rules name (deliverables, verbatim drafts, code blocks, the project lead's templates) are not refused.
3. The line «Count the words ...» is removed from the global CLAUDE.md through rules-kit:edit-rules, after the hook works.

## Status
Hook built (dev-kit 0.1.171, plugins/dev-kit/hooks/word-caps.py, tests tools/tests/test_word_caps.py, doc docs/features/keep-replies-within-the-word-caps.md); reviewer found no confident problems, item cap made per sentence after its doubt.
Criterion 3 dropped: the Lead decided (2026-12-03) to keep the line «Count the words ...»; the hook notes a miss only after the reply is sent, the line prevents it before, so they complement each other.
Spend: ~1% of the weekly limit, estimate; API: 0 USD
