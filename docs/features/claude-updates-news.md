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
ClaudeDevKit retro. The retro decides whether each needs a change and fixes it through its approver and replay. The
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

### A reminder a day before the end
A benefit that must be pressed by hand gets a second push at 12:00 on the day before its end: «Безкоштовне скидання лімітів
Claude згорить завтра о 08:59, якщо ще не натиснув: Налаштування, Використання». One that works by itself, or has no stated end, gets
none. A first push that goes out that late says «завтра» or «сьогодні» itself, and no reminder follows. The article of a
live benefit is read again daily; a changed end moves the reminder.

### Rumours once a week
Rumours about Claude (seen in tests or leaks, not released) come as one push on Sunday at 12:00: «Чутки про Claude за
тиждень: чат і Code хочуть об'єднати; тестують нову модель». An empty week sends none; one not sent within 2 days is dropped.
Why: owner, 2026-12-23: «Ок».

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
- A help center article announces double use and a free reset with different ends: two pushes come, and one reminder, for the reset.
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
  the retro's local folder. One waiting news line makes the ClaudeDevKit retro due (at most once in 20 hours);
  `rules-kit news-copies` then commits the versions of each day into `docs/claude-news/`, one commit per day (not in a
  plugin: the Claude Code changelog alone is 1.7 MB). Known defects: open bug issues with
  50 or more reactions, and those labelled `oncall` (taken by Anthropic staff). Tests: `tools/tests/test_claude_news.py`.
- `plugins/rules-kit/scripts/claude_benefits.py`: the benefits and the rumours, called by the daily check: the texts not
  judged yet, the live benefits and the owner's plan in the news folder of the retro's local folder (`rules-kit benefits`
  lists them, `--plan` sets the plan), one small headless call each, dated push files in `push-queue` of the dev-kit state folder.
  Tests: `tools/tests/test_claude_benefits.py`.
- `plugins/pc-kit/scripts/watch-servers.ps1` (`Invoke-PushQueue`): sends each push file when its time comes, once.
  Tests: `tools/tests/test_watch_servers_push_queue.py`.
- `plugins/rules-kit/skills/retro/SKILL.md` (step 4, the facts keeper): news to the facts keeper, the copies and
  the source in the commit, the title search into retro findings, a `ПУШ` to the Lead for a big update (a
  background session's own push is refused).
- `plugins/dev-kit/agents/facts-keeper.md` and the "How to use" of `plugins/dev-kit/claude-facts.md`: news candidates.
