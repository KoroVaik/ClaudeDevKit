# A push about Claude events the owner would miss

Status: talk open. A talk with the owner; no screen, so agreed points go to a section «Owner's approval» here.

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

## Unofficial sources tested

Owner, 2026-12-23: «може іще знайти якісь ресурси для отримання інсайдерськой чи іншой інфи. Типу редіт чи щось типу того».
Tested with a plain script that day: https://www.testingcatalog.com/tag/claude/rss/ works (leaks and tests of Claude
features; its latest titles did not name the promotion); Reddit RSS refused (404, 429); Hacker News search works, but the
popular posts are mostly opinions. Today's rule in `docs/features/claude-updates-news.md` allows official sources only.
