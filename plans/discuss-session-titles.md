# Discuss: session titles on the phone show what waits (open questions and so on)

Status: talk started 2026-12-17 by the Lead on the owner's ask.

Owner words (2026-12-17, verbatim): «Скажи, а чи важко змінювати назви сесій? Це багато токенів забирає? Наприклад, я хочу бачити в списку сесій на телефоні в назвах, типу в дужках, скільки чи там питання відкрите, чи скільки їх і так далі. Відкрий дискашн, поговоримо про це.»

What the Lead already told him: a title change is one web call that a script makes (no model, so no tokens); the facts are in `plugins/dev-kit/claude-facts.md`, "The app's session title is set once, at the first Remote Control connect" (PUT of the title works and stays). Not checked yet: how often the phone list refreshes a changed title, and whether a title change pushes a notification.

Feature file: write `docs/features/session-titles-show-state.md` once the talk settles what the owner gets.
