# Messages between sessions through a mailbox

Feature: [docs/features/session-mailbox.md](../docs/features/session-mailbox.md); commands: [docs/tech/project-lead.md](../docs/tech/project-lead.md), «Mailbox».

Status: built (dev-kit 0.1.184, pult 0.1.56, rules-kit 0.1.13); live check of a real batch still open (feature «Open»).

## Build

Open doubts, below the review threshold:

- The 2-minute window follows only the first reply after the owner's last message (a later event-driven reply opens none).
- If `mail send` fails on an unreadable session list, the hook still refuses a SendMessage of ГОТОВО, ЧЕКАЮ, ПРОДОВЖУЮ (the sender retries as for a failed send).
- One watcher test run once failed on two mail tests, cause unknown.
