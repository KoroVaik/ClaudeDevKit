# The over-cap hint reaches the session

Status: started 2026-12-16 by the Lead (BACKLOG defect found by «Retro: ClaudeDevKit», 2026-12-16, marked first).

BACKLOG item: the over-cap hint often never reaches the session; likely cause, not verified: `plugins/agent-kit/hooks/word-caps.py:283` reads the transcript at Stop before the last reply is written (`mistake-form.py` takes `last_assistant_message`).

Success criterion: the cause is checked; a reply over the word caps gets the hint at Stop every time (a test with the Stop input as the host sends it); hook tests green; the BACKLOG item is closed; agent-kit version bumped with its release mark.
