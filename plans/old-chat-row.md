# The old chat stays as a second row after a custom compact

## The owner's words (2026-12-31, 12:28, with a shot of the desktop app's list)

«чогось лишається відкритой інша сесія після компакта»: «(>) Discuss: Меню на кілька днів» and under it «Discuss: Меню на кілька днів» with no mark.

## What was found (checked 2026-12-31, 12:28)

- The talk moved at 12:25:32 (`servers.log`, MOVE). The old chat is `31f08b56-593e-4b0a-adc1-e5464c26b273` in the project folder of the worktree `multi-day-menu` of Zhratva, last written 12:25; the new one is `fc984d6b`.
  No session process runs for the old chat (`claude agents --json`).
- `plugins/dev-kit/scripts/old_chats.py` hides such chats by the app's own mark `archived.json`. It waits QUIET_SEC (10 min) after the last write and runs at most once in 10 min, so there was no mark at 12:28.
- By `plugins/dev-kit/claude-facts.md`, "The desktop app lists every chat file of the last 48 hours", the mark took the row away after an app restart. Whether the app rereads marks with no restart was never tried.
  The app shows a new row with no restart, so it does rescan the folder.

## What to do

1. Read in the app's code (read-only) when it rescans the chat files, whether it rereads `archived.json` then, and whether a mark written before the app first lists the old chat keeps the row from ever showing.
2. Choose by that: for example the mark is written right at the move, once the new chat is live and the old file takes no more writes. A wrong mark on a live chat must stay harmless as now; a failed move, which brings the old chat back, must not leave it hidden.
3. When only an app restart can help, say so with the place in the code: then no change beyond what helps, and never restart the owner's app.

The new fact goes to the `dev-kit:facts-keeper` helper. No look at the owner's screen: what only he can see goes into the report as one line.

## Success criterion

A dry replay of this move (old chat, new chat, times) gives the mark at the moment chosen in step 2, and a failed move gives none: tests. The app's behaviour is told with its proof in the app's code.

## Result (2026-12-31)

- The app's code (desktop app 20.10192.1.0): it lists the chat files anew and reads each `archived.json` from disk at every look at its list, so a
  mark needs no restart; a mark written before the first look makes the row come as archived. How often the page looks is in the site's code: not known.
  Only a message a person typed after the mark brings the row back. Places in the code: `claude-facts.md`, "The desktop app lists every chat file of the last 48 hours".
- `old_chats.py` marks the chat a compact left at the Watcher's next minute check, by the `MOVE` / `HANDOFF*` line of `servers.log`. A failed
  move, a move whose `/clear` failed, and a chat written after the line get no early mark. `watch-servers.ps1` is not changed.
- Checked: tests with this move's times; a read-only look at the real files less than 10 minutes after the move (the old rule still kept it) picked exactly this old chat.
- Not checked: that the row goes on the owner's screen with no restart (only he sees it).

## Spend

Spend: <0.1% of the weekly limit, estimate; API: 0 USD
