# Launch line match ignores case

Retro task (urgent): in plugins/dev-kit/hooks/lead-reply-form.py:54 add re.IGNORECASE to LAUNCH_RE (observed over 3 days: 115 event turns, 13 with early text, 12 hook nudges, 8 of them false). Item: dev-kit/silent-turn-launch-line-false-catch.

Source: the ГОТОВО of «Retro: ClaudeDevKit» 2026-12-14 (task line). Pass the item to `rules-kit change --item` as its key says.

Success: the change is made with a test that fails before it and passes after; the item is closed through rules-kit.

Done: LAUNCH_RE ignores case; test case added (failed before, passes after). Spend: no paid calls.
