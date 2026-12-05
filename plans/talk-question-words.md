# talk.py question words

Status: done 2026-12-05 (rules-kit 0.1.15); four new cases in tools/tests/test_parts.py fail on the old code and pass now.

Source: BACKLOG.md entry «talk.py question words miss some owner forms (false talk_check hits)» (Retro: Job, 2026-12-05).

What: in `plugins/rules-kit/scripts/talk.py`, add «чо», «нахера», «яком» to `QUESTION_WORDS`, and skip a leading number at the start of a message (e.g. «1 так ...») before matching the first word.

Success criterion: `talk.py` given messages starting «чо ...», «нахера ...», «яком ...» and «1 так ...» reports no false `talk_check` finding; existing rules-kit tests pass. Bump the rules-kit version with its release mark; remove the BACKLOG entry in the same branch.

Spend: <0.1% of the weekly limit, estimate; API: 0 USD
