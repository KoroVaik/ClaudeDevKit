# Weekly retro report template; any session messages others on the owner's ask

Status: started 2026-11-29 by L: ClaudeDevKit, from a message of «Retro: тиждень» relayed on the owner's request
(his words checked in that session's transcript by the Lead).

## Owner's words (Retro: тиждень, 2026-11-29)

«давай тут затвердим темплейт репорту. Додай розділи з тайтлами.»; «придумай таблицю або декілька таблиць щоб було не
так розмито і спочатку основна і цікава інф а далі деталі менш мажливі окремим блоком»; «В деталях не дуже зрозуміло
про що ти пишеш, заголовки незрозумілі. Те що еороткі це ок»; «Не требп пояснення, текст і так розтягнутий»; «Чи є
розділення по лімітам і логічним проблемам?»; «Окей». Then: «Чому не пише іншим»; «Абсолютно всі типи сесій повинні
вміти писати іншим сесіям якщо це прошу я»; «Так».

## 1. New template for `rules-kit weekly`

The approved template with its rules and example: `plans/weekly-report-template.md` (copied from that session).
Build it into `plugins/rules-kit/scripts/retro.py` (the `weekly` report): Markdown headings and 2-3 column tables
readable on a phone; main block first (heading with the limit %, «Куди пішли токени», «Проєкти» with shares under 1%
merged into «інші», «Найдорожчі задачі», «Проблеми з витратами» with share and state), then `---` and «Деталі»
(«Проблеми в роботі» with count and state, helpers and rules in plain words, error counters, the cheaper-model check
as one line while it has no runs). No explanations under headings.

## 2. Every session type may message other sessions when the owner asks

Today `plugins/rules-kit/skills/weekly-retro/SKILL.md` point 4 says «this session sends no message to any session»
(no reason found by the retro session). Find every such ban in all session types (Lead, Manager, Discuss, Retro,
Docs, weekly retro, Pult hub, task sessions via start-session) and make an exception: when the owner asks in that
session, it messages the named session; the message says at once that it is sent on the owner's request (it may
arrive mid-work). Keep a ban's other reasons if one is found (for example the permission-mode hold to the Pult hub's
session: say how such a send goes, e.g. through `plugins/pult/scripts/send-to-lead.ps1` or the default-mode sender).
Rule edits follow `rules-kit:edit-rules`.

## 3. The main block shows the last closed week (owner, «Retro: тиждень», 2026-11-29, relayed by the Lead)

The main part of the report shows the last closed weekly-limit window in full (the weekly.jsonl archive, or `collect`
over that window), compared with the window before it; the current window is one line «Зараз витрачено N%». Why:
the report took the current window while the autostart runs every 7 days, so the owner never saw a full week. Also
check that a missed start day does not lose that day's data. Check: after 02.12 the heading reads 25.11 - 02.12.

## Done (2026-11-29)

- 1 and 3: `rules-kit weekly` renders the template from `spend-kit stats --json --week -1` (the last closed window;
  causes counted from transcripts when the archive line lacks them) plus the retro items; the current window is the
  line «Зараз витрачено N%.». A missed start day lost data: `archive_previous` archived only the newest closed window;
  it now archives every missing one up to 21 days old (`spend.py`, `closed_windows`). Items with status `handed`
  count as planned. rules-kit and spend-kit must be released together (an old spend-kit has no `--json`).
- 2: the owner-ask rule lives in `plugins/dev-kit/messages.md` ("On the owner's ask"); each ban (Manager, Lead to
  owner-started sessions, Discuss, Retro, Docs, Retro: тиждень, Pult hub) points to it. `send-to-lead.ps1` takes a
  non-lead name only for a live session and only with a kind word then «На прохання власника» (Lead's yes, 2026-11-29).
  Not checked: delivery from the bypassPermissions sender to a default-mode owner session or to the hub.

Spend: ~0.7% of the weekly limit, estimate; API: 0 USD

## Success criterion

`rules-kit weekly` prints the report in the approved template on real data; every session type's rules allow a
message to another session on the owner's ask, with the «на прохання власника» opening; tests and lint pass.
