# Claude updates news

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
Claude changes every day: new versions of Claude Code, the desktop and phone apps, claude.ai, the cloud sessions,
new models, fixed and newly known defects. The Claude facts file would learn only from what sessions met in their
work. This feature reads the official news every day, so agents work from current facts, the rules that rely on an
outdated fact get fixed, and the owner hears about the big updates, of every temporary benefit Claude gives him, and once
a week of the rumours.

## Rules
### Everything about Claude, from official sources
The scope is every Claude update: fixed defects, newly known defects, new features and models, for the desktop app,
the phone app, claude.ai, Claude Code in the console and in the cloud. Sources are official pages only: the Claude
Code changelog, the apps changelog (claude.com/changelog), the API release notes, Anthropic news, the help center's
Account management articles (promotions are announced there), the models and
model deprecations pages, the status incidents feed, the Claude Code and platform docs indexes (llms.txt). Known
defects come from the Claude Code GitHub issues through a narrow filter (for example widely upvoted bugs), never the
whole stream: it brings dozens of new issues a day. One unofficial source, the TestingCatalog Claude feed, is read only for the
weekly push of rumours; nothing from it reaches the Claude facts file.
Why: owner, 2026-12-17: «всі аспекти, які стосуються кода, там, моделей і фічей, тобто всього».

### Checked daily, Claude reads only what changed
A plain script with no model fetches each source every day and compares it with the saved copy. Claude runs only
when a source changed and reads only the added text, never the whole page. Two small calls stand beside it: one per new
article, news post or day of apps changelog lines (is there a temporary benefit in it), and one a week for the rumours.
Why: owner «так», 2026-12-17. Measured that day: about 1,200 new words a day from three daily-changing sources;
a facts-keeper run costs a median 0.013% of the weekly limit, so a daily run is about 0.1% a week.

### One knowledge base: the Claude facts file
News goes into `plugins/dev-kit/claude-facts.md`, which agents already read, through its only writer, the
`dev-kit:facts-keeper` agent. A news item updates the matching entry or adds a new one; one home per fact. Each
git commit that changes the file names the source article or page behind the change.
Why: owner «так», 2026-12-17: agents must not search two places.

### A text copy of each source, overwritten on change
A text copy of each source page is kept in the repository, one file per page, overwritten when the page changes, so
git keeps every past version. A new page (a news post) gets its own file. A facts entry cites the copy, so it
stays readable after the page is rewritten.
Why: owner, 2026-12-17: «можна і копії статей просто міняти, в гіті це буде зберігатися».

### Outdated rules fixed by the retro, not by the owner
When a facts entry changes, the instructions that cite it by its title are found by search and handed to the
ClaudeDevKit retro, for its next fixing run. The retro decides whether each needs a change and fixes it through its approver and replay. The
owner is asked only when the retro is in real doubt; he never gets a stream of proposals.
Why: owner, 2026-12-17: proposals he would approve without reading are noise; «лід має якось сам зрозуміти, чи
варто це вносити».

### A phone push for a big update
A big update (a new model, a new feature that changes how the owner or the agents work) gives the owner one short
phone push, outside the Lead's chat; about once a week is expected, with no cap. Small fixes give no push. If the pushes come too
often, they are removed. A benefit already pushed (below) gets no second push as a big update.
Why: owner, 2026-12-17: «нехай шлеться... Якщо їх буде забагато, то приберемо».

### A push for every temporary benefit
Every temporary benefit from Claude (more use, a free reset of the limits, credits, a discount) gives one push, also when
nothing has to be pressed: what is given, until when, what to press. For example «Claude дає вдвічі більше використання до
4 січня, натискати нічого не треба». One article may hold several benefits; each has its own push. The same benefit
from a second source gives none. Times are this PC's time. An end the source does not state: «строк не вказано».
A benefit is left out only when its text plainly excludes the owner's plan; in doubt it is sent.
Why: owner, 2026-12-23: «якби я не гоянув то тупо пропустив би подію»; the Holiday 2026 offer stood only in the help center.

### Reminders come more often as the end gets near
Only a benefit you must press by hand gets reminders: «Безкоштовне скидання лімітів Claude згорить завтра о 08:59, якщо ще не
натиснув: Налаштування, Використання». One that works by itself, or has no stated end, gets none.
- A limit reset: the reminders count down to its end, or to 23:00 of the last evening when it ends between 23:00 and 10:00.
  The first comes 24 hours before that, each next one after a third of the time left, never less than 30 minutes; in the last
  2 hours every 30 minutes. After a night one comes at 08:00, when at least 30 minutes are left then.
- Any other benefit: two, at 12:00 and 20:00 of the last evening's day (for an end later in the day: of the day before).

A reminder whose time has passed is dropped, never sent in a heap: at most the latest one comes. A first push that goes out
that late says «завтра» or «сьогодні» itself and stands for the reminder due then. The article of a live benefit is read
again daily; a changed end moves the reminders.
Why: owner, 2026-12-25: «має бути чим ближче до згорання вигоди, тим частіше мають бути нотифікації»; the holiday reset expired
unused on that day.

### An alarm line in every Lead's chat, for a limit reset only
From the first reminder until you press or it ends, each Lead's reply opens with a line in capitals: «🚨 РЕЗЕТ ЗГОРИТЬ ЗАВТРА О
08:59. НАТИСНИ: САЙТ CLAUDE, НАЛАШТУВАННЯ, ВИКОРИСТАННЯ». It starts no turn of its own.
Why: owner, 2026-12-25: «щоб я на це 100% звернув увагу разом із пушем. Це для таких суперкритичних моментів».

### «натиснув» stops the reminders
DevKit cannot see the button. Write «натиснув» in any Lead's chat: the reminders and the alarm line stop at once, and the Lead
says so. When the word may be about something else (no reminder runs yet, the reminders of several benefits run, other words beside it),
nothing stops by itself: the Lead reads what you mean.

### Rumours once a week
Rumours about Claude (seen in tests or leaks, not released) come as one push on Sunday at 12:00: «Чутки про Claude за
тиждень: чат і Code хочуть об'єднати; тестують нову модель». An empty week sends none; one not sent within 2 days is dropped.
Why: owner, 2026-12-23: «Ок».

### An offer listed before the check began is read too
What a source that may announce a benefit already lists at the first check is read once for one; a help center article listed
before without being read, too. It is no news for the Claude facts file.
Why: on 2026-12-24 the holiday article was already in the list at the first look, so it was never read and no push came.

### When these pushes wait
No benefit or rumour push comes from 23:00 to 08:00; it waits for the morning. Your full stop holds them all
([Stop everything automatic](stop-everything-automatic.md)); after it a benefit still live is sent, an ended one is dropped.

### Known limits
- A benefit shown only inside an app is missed.
- The check runs once a day, with the first session start of a retro project that day.

## Acceptance criteria
- A new Claude Code version appears in the changelog: within a day its facts reach the Claude facts file, and the
  commit names the changelog.
- A day with no change on any source runs no model, save the one weekly call for the rumours.
- A help center article announces double use and a free reset with different ends: two pushes come, and reminders for the reset only.
- A reset ends at 08:59: on the day before the reminders come at 08:00, 12:20, 15:53, 18:15, 19:50, 20:53, 21:35, 22:05 and
  22:35, and the last one at 08:00.
- Guest passes that must be taken by hand end at 15:00: two reminders, at 12:00 and 20:00 of the day before.
- The owner writes «натиснув» while the reminders of one reset run: no more pushes and no alarm line, in any chat.
- He writes «ще не натиснув»: the reminders go on.
- An offer is already in the help center list at the very first check: its push comes.
- The same offer then shows in Anthropic news: no second push.
- The reading of an article fails or falls into a full stop: the article is read the next day.
- A benefit is found at 02:00: the push comes after 08:00.
- A changed facts entry that a skill cites: the next ClaudeDevKit retro reviews that skill, with no owner question
  unless it is in real doubt.
- A new Claude model is announced: the owner gets one phone push about it.
- A source page rewritten: its saved copy is overwritten and the old text is in git history.

## Built in
- `plugins/rules-kit/scripts/claude_news.py`: the daily check of the sources with no model, run by the full
  `rules-kit scan` when ClaudeDevKit is a known project; text copies, each day's changed versions and the added lines in
  the retro's local folder. One waiting news line makes a small session of its own due, «Retro: news ClaudeDevKit» (at most once in 20 hours; `rules-kit due`, `news`);
  `rules-kit news-copies` then commits the versions of each day into `docs/claude-news/`, one commit per day (not in a
  plugin: the Claude Code changelog alone is 1.7 MB). Known defects: open bug issues with
  50 or more reactions, and those labelled `oncall` (taken by Anthropic staff). Tests: `tools/tests/test_claude_news.py`.
- `plugins/rules-kit/scripts/claude_benefits.py`: the benefits and the rumours, called by the daily check: the texts not
  judged yet, the live benefits and the owner's plan in the news folder of the retro's local folder (`rules-kit benefits`
  lists them, `--plan` sets the plan), one small headless call each, dated push files in `push-queue` of the dev-kit state folder, and the list of what must be
  pressed (`benefit-alarms.json` there).
  Tests: `tools/tests/test_claude_benefits.py`.
- `plugins/dev-kit/scripts/benefit_alarm.py`: the alarm line and the word «натиснув» (`benefit-pressed.json` in the same folder; the commands
  `pressed` and `not-pressed` for the Lead), run by `plugins/dev-kit/hooks/lead-mail-inject.py` at each prompt of a Lead. The reply checks leave the
  line out (`ALARM` in `plugins/dev-kit/scripts/unchanged_line.py`). Tests: `tools/tests/test_lead_mail_inject.py`, `tools/tests/test_lead_reply_form.py`.
- `plugins/pc-kit/scripts/watch-servers.ps1` (`Invoke-PushQueue`): sends each push file when its time comes, once; none of a pressed benefit.
  Tests: `tools/tests/test_watch_servers_push_queue.py`.
- `plugins/rules-kit/skills/retro/SKILL.md` ("The news run"): news to the facts keeper, the copies and
  the source in the commit, the title search into retro findings, a `ПУШ` to the Lead for a big update (a
  background session's own push is refused).
- `plugins/dev-kit/agents/facts-keeper.md` and the "How to use" of `plugins/dev-kit/claude-facts.md`: news candidates.
