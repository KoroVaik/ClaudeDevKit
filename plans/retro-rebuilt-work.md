# Retro sees work rebuilt from scratch across sessions

Status: started 2026-12-16 by the Lead (owner «так», 2026-12-16 12:12).

Owner's words (via «Discuss: Картка нового типу страви», Zhratva, 2026-12-16): «І ретро не замітило такой критичной проблеми... пічально», «Скажи жев кіт ліду, щоб розглянув це».

Source: IDEAS.md, «Retro sees work rebuilt from scratch across sessions» (what, why, cheapest test). The entry is removed when this is built.

Success criterion: the new retro signal, run on the Zhratva transcripts of 2026-12, lists web-kit:shot-taker's screenshot scenario files as work written from scratch in 3 or more sessions; existing retro tests stay green.

## Result (2026-12-16)

Built: rules-kit 0.1.38 (`write_shapes` in `retro_analyse.py`, the `rebuilt artifact` block in `retro.py` beside `script candidate`), dev-kit 0.1.264 (problem kind `rebuilt_artifact`). A helper's Write calls and Bash `cat > f <<E` heredocs give an (extension, opening shape) pair: the first 24 characters without spaces or quotes, digits folded to 0; `.md`, `.txt`, `.log` are skipped as a helper's normal product. The same helper type with the same shape in 3+ sessions gives `- N project(s) | N sessions | rebuilt artifact | <agent> writes <ext> from scratch: <shape>`, routed to the helper's plugin set, else the one project's own set.

Check on Zhratva subagent transcripts of 2026-12: web-kit:shot-taker `.json` scenarios in 9 sessions (`{size:0x0,scale:0,shots:`), 6 and 4 more with `setup`/fractional scale. Shot-taker writes most specs by heredoc, so Write alone would have missed them. Also flagged: rules-kit:rule-reviewer scratch `.py` (4), recipe-arbiter / recipe-worker output `.json` (3) - the last two are data results, a known source of noise.

Tests: new `test_a_helper_writing_the_same_kind_of_file_in_three_sessions_is_a_rebuilt_artifact`; test_retro, test_retro_stages, test_retro_messages, test_records_problems, test_records_derive green.

Spend: subscription only, no API calls.
