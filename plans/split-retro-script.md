# Split the retro script by stage

Retro task: split plugins/rules-kit/scripts/retro.py into stages with tests, before the next fix there; behaviour unchanged. Item: rules-kit/weak-code-retro.

Source: the ГОТОВО of «Retro: ClaudeDevKit» 2026-12-15 (task line). Pass the item to `rules-kit change --item` as its key says.

Success: the change is made with a test that fails before it and passes after; the item is closed through rules-kit.
