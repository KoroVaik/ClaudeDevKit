# long-commands.py refuses any sleep with a read of tasks/*.output

Status: started 2026-12-17 by the Lead from a task line of the retro (Retro: ClaudeDevKit, 2026-12-17); no owner ask.

Task line: hooks/long-commands.py відмовляє будь-який sleep з читанням tasks/*.output; виняток записати в docs/features/run-long-commands-in-the-background.md (item agent-kit/sleep-poll-under-limit)

Spend: subscription only, API 0 USD.
Result: done 2026-12-17, branch c/sleep-poll-under-limit (agent-kit 0.2.22); hook refuses any sleep with a tasks/*.output read; tests pass; rules-kit change recorded.

The item key is in brackets; pass it to `rules-kit change --item` as the retro skill says; the item record holds the evidence.

Success criterion: the change does what the task line says, with a test or a measured result, and the affected plugin bumped with its release mark.
