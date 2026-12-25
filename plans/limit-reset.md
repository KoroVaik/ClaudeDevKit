# Where did the limit reset go

Status: started 2026-12-25 by the Lead; a talk with the owner («Discuss: Куди дівся резет»).

The owner's words, 2026-12-25 14:13, right after he had every session stopped at 99% of the weekly limit: «подивись куди дівся
резет, чи він автоматично використався? Запусти діскас».

The question first: did he have a free reset of the limits, is it still there, and if not, when and by what was it used (by itself, by
a button in a Claude app, by a session)? Only then, if he wants it, how DevKit should watch such a reset.

## Read by the Lead (2026-12-25, not a conclusion)

- «Резет» is read as the free reset of the limits from the Holiday 2026 promotion. `docs/features/claude-updates-news.md` speaks of an
  article with double use and a free reset with different ends. The article: https://support.claude.com/en/articles/19096155-holiday-2026-usage-promotion
  (its address is in `docs/claude-news/help-account.md`, line 20; its text was not read).
- The store (`dev-kit-records`, view `limits`): the weekly limit went back to 0 on 2026-12-16 and 2026-12-23 at 15:00 UTC, its usual
  times. Since 2026-12-23 it only grew, to 99% on 2026-12-25 13:13 UTC; the small dips are late readings of single sessions. So no weekly
  reset outside the schedule shows there.
- The 5-hour limit is not checked: it reached 100% on 2026-12-25 in the hour of 11:00 UTC, and the Watcher logged its return at 12:10 local
  time (`~/.claude/pc-kit/logs/servers.log`, LIMIT-BACK). Whether a return came before its due time is not compared.
- Not looked at: what the account itself shows (his Chrome needs his yes), the pushes about the promotion sent to him, transcripts.

## Found in the talk (2026-12-25)

- The holiday reset was never used and expired on 2026-12-25 at 08:59 local time. The article: "Use your reset by December 24 at 11:59pm PT", "It
  expires if you don't use it", "Your limits don't reset automatically". It would have cleared the weekly usage; the weekly limit shows no fall
  from its start (2026-12-21) to its end other than the usual one of 2026-12-23 16:00.
- He believed it was still there: at 11:50 on 2026-12-25 he told a session he had a reset and must use the week up fast. It had expired by then.
  The Lead had told him the date on 2026-12-23 at 18:02.
- No reminder came. The help center was a new source; its first copy (2026-12-24 00:03) counts as old news (`compare` in `claude_news.py`), so the
  article already on the list was never judged, and `benefits.json` holds no benefit. A defect.
- Another reset, for Fable (article 17506494, until 2027-03-09 08:59), gives back only what Fable used, and refills the 5-hour window. A
  «Скинути безкоштовно» button was on his screen on 2026-12-21. Whether it is still there: not checked, only his account shows it.

## Limits of this talk

- 99% of the weekly limit is used; it resets on Wednesday 2026-12-30 at 16:00. Few turns, few and cheap helpers.
- Everything automatic is off by his order (`dev-kit-autostart`): do not switch it on. Messages between sessions are held, so the Lead gets
  this talk's letters only after he says «увімкни».

## Owner's approval

None yet.
