# Session titles show open questions

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
In the session list of the Claude phone app you see at once which sessions wait on your answer and on how many questions.
Why: owner, 2026-12-17: «я хочу бачити в списку сесій на телефоні в назвах, типу в дужках, скільки чи там питання
відкрите, чи скільки їх».

## Rules

### The count stands first
A session with open questions to you is titled `(2) L: ClaudeDevKit`; with none, its bare name. `(?) L: ClaudeDevKit`
means the script cannot tell whether a question is still open. Nothing else is added.
Why: the phone cuts a long title at its end.

### It changes by itself
The count changes when a session's reply asks or closes a question. A bare answer («так», «+», numbers) clears it at once.
After any other message it goes only on a clear answer or when work starts; in doubt the title shows «(?)» until the next
question. A script on the PC compares the titles with the sessions every minute and repairs a wrong one.
With the PC off or offline the phone keeps the last title.
A reply that ends with a plain question, outside a question block, shows «(?)» too. A question with buttons counts too. A failed title change is tried again by itself.
For a Lead it is every question that waits on you, not only the ones it shows. A script does it, with no model call and no tokens.
A title change raises no notification.
Why: owner, 2026-12-18: «Подумай як зробити все надійно і щоб не витрачати лишні токени на цей механізм»; «краще
невідомий ніж хибний».

### A push does not repeat the count
The phone titles a push with the session's title, count included, so the push text names the question without «і ще N».
Why: owner, 2026-12-18: «чи там дублюватимуться ці каунтери».

### Pilot
Built as a trial; the owner looks at it in use and then keeps, changes or drops it.
Why: owner, 2026-12-18: «це буде пілотна спроба».

## Acceptance criteria
- A session asks two questions: its title in the phone list starts with «(2)» ("The count stands first").
- The owner answers «так» and the next reply asks nothing: the title is the bare name ("It changes by itself").
- The owner writes a side remark and the reply asks nothing: the title starts with «(?)» ("It changes by itself").
- A push of a session with two open questions shows «(2)» once, in its title ("A push does not repeat the count").

## Built in
- `plugins/dev-kit/scripts/title_count.py`
- `plugins/dev-kit/hooks/title-count.py`, `plugins/dev-kit/hooks/hooks.json`
- `plugins/dev-kit/scripts/self_push.py` (the question a push names)
- `plugins/pc-kit/scripts/watch-servers.ps1` (the check every minute)
- `plugins/pc-kit/scripts/sync-app-titles.py`
- Tests: `tools/tests/test_title_count.py`, `test_watch_servers_titles.py`, `test_sync_app_titles.py`, `test_self_push.py`
