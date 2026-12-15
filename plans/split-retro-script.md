# Split the retro script by stage

Retro task: split plugins/rules-kit/scripts/retro.py into stages with tests, before the next fix there; behaviour unchanged. Item: rules-kit/weak-code-retro.

Source: the ГОТОВО of «Retro: ClaudeDevKit» 2026-12-15 (task line). Pass the item to `rules-kit change --item` as its key says.

Success: the change is made with a test that fails before it and passes after; the item is closed through rules-kit.

Result: retro.py split into five stage modules (retro_analyse, retro_items, retro_messages, retro_talk, retro_spend), retro.py 2421 lines; new test tools/tests/test_retro_stages.py fails on the old code, full suite OK; rules-kit 0.1.37; item rules-kit/weak-code-retro closed through `rules-kit change --item`. Branch c/split-retro-script, pushed.

Spend: ~0.4% of the weekly limit, estimate; API: 0 USD
