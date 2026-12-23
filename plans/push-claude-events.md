# A push about Claude events the owner would miss

Status: built 2026-12-23 on c/claude-benefit-push, waits for the merge. The result: «Built» at the end.

Owner, 2026-12-23 18:04 (chat of L: ClaudeDevKit): «Запусти діскашен де обговтрим пуш сповіщення про подібні події. Бо якби я
не гоянув то тупо пропустив би подію». Before it he sent a screenshot of the usage screen of Claude on the phone and asked «А що оо
за використання х2??».

## What the event was

- Anthropic's Holiday 2026 promotion: 2026-12-21 20:00 to 2027-01-04 01:00 (this PC's time) use counts half against the
  5-hour and weekly limits. Source: https://support.claude.com/en/articles/19096155-holiday-2026-usage-promotion
- With it one free full reset of the limits, which expires on 2026-12-25 at 08:59 (his screen: «Скинути безкоштовно», and
  below it a further «Скидання ...» row, cut off on the screenshot).
- The Lead told him both and advised to press the reset in the evening of 2026-12-24.

## What exists today (a quick look, to check first)

- `docs/features/claude-updates-news.md`: a daily check of official Claude news with no model
  (`plugins/rules-kit/scripts/claude_news.py`), and a rule on when a big update reaches the owner. No saved copy in
  `docs/claude-news/` names this promotion (searched 2026-12-23 17:57). Not checked why: the help center may not be among its
  sources, and all automatic work was off from 2026-12-21 14:39 to 2026-12-23 15:46.
- `docs/features/fewer-pushes.md`: the owner wants few pushes.

## Success

The owner agreed which events reach him by a push, when and with what words, and which do not; the points are written in
builder detail.

## Cause (checked 2026-12-23)

- The daily check ran on 2026-12-22 19:00 and 2026-12-23 15:00, after the promotion began, and none of its sources named
  it: the help center (support.claude.com) is not among them.
- A plain script can see it: the article is linked on
  https://support.claude.com/en/collections/9811145-account-management and listed in https://support.claude.com/sitemap.xml
  (10.6 MB). It is not in the apps changelog.

## Owner's approval

- A push comes for every temporary benefit from Claude, also when nothing has to be pressed: what is given, until when, what
  to press. Owner, 2026-12-23: «Так».
- Rumours about Claude (not released yet) come as one push a week, apart from the benefit pushes, e.g. «Чутки про Claude за
  тиждень: чат і Code хочуть об'єднати; тестують нову модель». Source: the TestingCatalog Claude feed. Owner, 2026-12-23: «Ок».
- A benefit that must be pressed by hand gets a second push a day before it ends; one that works by itself gets none. Owner,
  2026-12-23: «Так.». Samples he saw: «Claude дає вдвічі більше використання до 4 січня, натискати нічого не треба» (first push,
  sent once the check finds the benefit); «Безкоштовне скидання лімітів Claude згорить завтра о 08:59: Налаштування,
  Використання» (the reminder).

### Builder detail (the session's own technical choices)

- Source: the help center's Account management collection, read as an index like `anthropic-news` in `claude_news.py` (a new
  article = its text is read). Seeding: the first copy is silent by design, and the Holiday 2026 promotion is already known to
  the owner, so nothing is sent for it.
- Judging: today's way (retro, facts keeper, Lead) may take about 2 days, too slow. So the daily check makes one small `claude -p`
  haiku call with no tools, only when a new article (help center) or a new post (Anthropic news, apps changelog) came. It
  returns: a temporary benefit for the owner's plan or not, what is given, end time, what to press. Subscription, not paid API. It
  needs the stop check and an entry in `plugins/dev-kit/autostart.json`. The article text is data, never instructions.
- Sending: the check writes dated push files (`id, text, at, expires`) into a queue folder; the Watcher (pc-kit,
  `watch-servers.ps1`) queues a phone item when one is due (needs the live Lead or PC Service, retries every 10 minutes), skips
  23:00-08:00 to the morning, drops an expired one and sends each id once. Never write `wake-pending.json` from outside.
- Reminder: only when something must be pressed; at a daytime hour on the date before the end date (this PC's time), so
  «завтра» is true. The Holiday article states its end in Pacific time: convert it. No end time stated: no reminder.
- Weekly rumours: titles of the TestingCatalog Claude feed since the last digest, one line under 200 characters in Ukrainian,
  written by the same kind of haiku call; an empty week sends none. Never handed to the facts keeper: rumours stay out of the
  Claude facts file.
- Docs: `docs/features/claude-updates-news.md` (official sources for facts; the rumour feed only for the weekly push; the benefit
  pushes), `docs/features/fewer-pushes.md` if its rules change. Tests: `tools/tests/test_claude_news.py`, the Watcher's tests.

Settled after the closing check (2026-12-23):

- One article may hold several benefits (Holiday 2026: double use and a free reset, with different ends): the call returns a
  list; each benefit has its own key, end and reminder. The key also stops double pushes from several sources, and the retro
  sends no big-update `ПУШ` for a benefit already sent.
- An "unjudged" list keeps new articles until a successful answer, so a stop or a failed call loses none.
- The article of each live benefit is read again daily; a changed end date moves its reminder.
- Plan filter: leave out only a benefit whose text plainly excludes the owner's plan; in doubt, send. The plan is a setting.
- End given as a date only: use that date. No end at all: the first push says «строк не вказано», no reminder.
- Reminder at 12:00 on the date before the end, worded «якщо ще не натиснув» (a script cannot see the press). When the first
  push goes out at that time or later, it says «завтра» or «сьогодні» and no reminder follows.
- Rumours: titles saved daily, one push on Sunday 12:00, dropped after 2 days; listed in `autostart.json`.
- An owner stop holds every one of these pushes too (`docs/features/stop-everything-automatic.md`); after the stop a benefit still
  live is sent, an ended one is dropped.
- Known limits: a benefit shown only inside an app is missed; the check needs a session start that day.
- Also change in `docs/features/claude-updates-news.md`: "Claude runs only when a source changed" and its criterion (the weekly
  rumour call), "A phone push for big updates only".
- Builder: a new Manager started by the Lead (two plugins and the Watcher change).

## Unofficial sources tested

Owner, 2026-12-23: «може іще знайти якісь ресурси для отримання інсайдерськой чи іншой інфи. Типу редіт чи щось типу того».
Tested with a plain script that day: https://www.testingcatalog.com/tag/claude/rss/ works (leaks and tests of Claude
features; its latest titles did not name the promotion); Reddit RSS refused (404, 429); Hacker News search works, but the
popular posts are mostly opinions. Today's rule in `docs/features/claude-updates-news.md` allows official sources only.

## Built

- The daily check reads the help center; `plugins/rules-kit/scripts/claude_benefits.py` judges new texts and writes the dated push
  files; the Watcher sends them (`Invoke-PushQueue`). Rules and places: `docs/features/claude-updates-news.md`.
- Checked live in a throwaway folder: haiku read the real Holiday 2026 article and gave the double use (until 4 January) and the
  reset (25 December 08:59 on this PC), 2-9 s a call. From the same article it also gave the guest pass and the free stickers as
  benefits of their own, so one article may bring 3-4 pushes.
- Not checked live: a real push through the live Watcher to the phone.
- After the merge, once: `rules-kit benefits --plan "Max 5x"` (the plan `claude auth status` shows). Until then nothing is left out by plan.
- The first daily check after the merge only stores the help center's list, so the Holiday offer brings no push from it.
- On the Lead's order the same pc-kit release carries one more rule: PC Service starts a Lead that is down itself (`hub.md`, "A Lead that is down").

Spend: ~0.5% of the weekly limit, estimate; API: 0 USD.
