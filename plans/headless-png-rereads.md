# A hook refuses browser_take_screenshot with a filename in web-kit's headless agents

Status: started 2026-12-17 by the Lead from a task line of the retro (Retro: ClaudeDevKit, 2026-12-17); no owner ask.

Task line: хук, що відмовляє browser_take_screenshot з filename у headless-агентів web-kit (item web-kit/headless-png-rereads)

The item key is in brackets; pass it to `rules-kit change --item` as the retro skill says; the item record holds the evidence.

Success criterion: the change does what the task line says, with a test or a measured result, and the affected plugin bumped with its release mark.

Spend: subscription only, API 0 USD.
Done: hook `plugins/web-kit/hooks/no-named-shot.py` (PreToolUse, deny when filename set), test `plugins/web-kit/tests/test_no_named_shot.py` passes; web-kit 0.4.26.
