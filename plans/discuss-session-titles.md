# Discuss: session titles on the phone show what waits (open questions and so on)

Status: talk started 2026-12-17 by the Lead on the owner's ask.

Owner words (2026-12-17, verbatim): «Скажи, а чи важко змінювати назви сесій? Це багато токенів забирає? Наприклад, я хочу бачити в списку сесій на телефоні в назвах, типу в дужках, скільки чи там питання відкрите, чи скільки їх і так далі. Відкрий дискашн, поговоримо про це.»

What the Lead already told him: a title change is one web call that a script makes (no model, so no tokens); the facts are in `plugins/dev-kit/claude-facts.md`, "The app's session title is set once, at the first Remote Control connect" (PUT of the title works and stays). Not checked yet: how often the phone list refreshes a changed title, and whether a title change pushes a notification.

Feature file: write `docs/features/session-titles-show-state.md` once the talk settles what the owner gets.

Owner confirmed (2026-12-17): the title updates itself when a question to him opens or closes, e.g. "L: ClaudeDevKit (2 питання)". He asked to check live first that it works on the phone.
Live test: PUT on this session's own title (`sync-app-titles.py --bridge cse_0118yroCsRhYcNQbrkG9BQxL <title>`), owner watches the phone list: how fast it shows, does it push.
Found (investigator): `sync-app-titles.py` runs only from `start-servers.ps1` and resets a title to the bare name; self-push state knows only "waits / not", no count.
Live test done (2026-12-18): the new title showed in the phone list without a manual refresh; with the Claude app closed a title change raised no notification (owner: «Ні»).
Owner agreed (2026-12-18, as a pilot: «Окей, це буде пілотна спроба»): the count goes to the start of the title, "(2) L: ClaudeDevKit"; with no open question the title is the bare name.
Owner's open point: does the count repeat in pushes? Being checked by a push test: does the phone title a push with the changed app title or with the local name.
