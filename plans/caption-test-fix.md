# Old picture caption test fails after agent-kit 0.2.20

Status: started 2026-12-17 by the Lead (defect found at the merge of agent-start-rules-weight).

Fact: `tools/tests/test_agent_kit_picture_caption.py`, test_underline_marks_and_emoji_are_dropped (line ~68), expects `caption_lines` to return plain strings; since agent-kit 0.2.20 (plans/caption-wrap.md) it returns (text, is_title) pairs, so the test fails on main. The new test `plugins/agent-kit/tests/test_picture_caption.py` was added then; check whether the two overlap.

Success criterion: both caption test files pass and cover the new behaviour with no duplicate test.

Result: old test now compares only the text of each caption line; the flag stays covered by the new test (no duplicate). Both files pass. Spend: subscription only, API 0 USD.
Status: done 2026-12-17.
