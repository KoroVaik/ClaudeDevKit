# Puzzled marks skip helper reports and session letters

Retro task: plugins/agent-kit/hooks/puzzled-marks.py must not count marks inside blocks of helper reports and session letters (only the owner's own words). Item: agent-kit/puzzled-marks-reads-reports.

Source: the ГОТОВО of «Retro: ClaudeDevKit» 2026-12-14 (task line). Pass the item to `rules-kit change --item` as its key says.

Success: the change is made with a test that fails before it and passes after; the item is closed through rules-kit.

## Done

The hook strips `<task-notification>` and `<cross-session-message>` blocks like pasted text; new test fails on the old hook, passes now.

Spend: no paid API calls (0 USD).
