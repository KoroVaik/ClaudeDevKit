# A check that Discuss questions read clearly

Retro task: a check, not new wording, so questions in «Discuss:» talks read clearly to the owner (as the Lead's question-reader check does for the Lead's window). Item: agent-kit/unclear-question-wording.

Source: the ГОТОВО of «Retro: ClaudeDevKit» 2026-12-14 (task line). Pass the item to `rules-kit change --item` as its key says.

Success: the change is made with a test that fails before it and passes after; the item is closed through rules-kit.

Done: Discuss first prompt runs dev-kit:question-reader on each new question; test tools/tests/test_discuss_question_reader.py fails before, passes after; item closed via rules-kit change.
Spend: ~1% of the weekly limit, estimate; API: 0 USD
