# Question reader flags already settled questions

Retro task: the dev-kit question-reader agent also gets the approved goal (the settled decisions of the talk or task) and answers «вже вирішено» for a question that re-asks a settled point. Item: dev-kit/talk-reasks-settled.

Source: the ГОТОВО of «Retro: ClaudeDevKit» 2026-12-15 (task line). Pass the item to `rules-kit change --item` as its key says.

Success: the change is made with a test that fails before it and passes after; the item is closed through rules-kit.

## Done

- The reader gets the approved goal and answers `N. вже вирішено: ...` for a re-asked settled point; the Lead drops such a question, a «Discuss:» session passes the points already decided.
- Tests: `tools/tests/test_discuss_question_reader.py` (two new tests fail on the old text, pass now).
- Spend: no paid API calls (0 USD).
