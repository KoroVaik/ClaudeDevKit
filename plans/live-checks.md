# Live checks the records can already answer

Task «M: Перевірки за записами», 2026-12-18. Items of [the backlog](../BACKLOG.md) that wait for a live look and may
already have one in the logs, the transcripts or the store of records. Read only, no owner, no test sessions.

## Items

1. A real «Design:» session gives two messages per item, each with its picture, and the hook sends back no good reply
   (Zhratva, transcript `235505e5`).
2. The stated wait is within about 2 times of the real one on a few new waits in Zhratva ([plan](wait-estimates.md), point 5).
3. The mailbox: a `ГОТОВО` sent while the owner talks with a Lead is merged within about a minute, with one line in that
   chat; the three open doubts of that item.
4. `(M)` on a session the owner opened himself, and `(!?)` after a dead process: `~/.claude/pc-kit/logs/servers.log`,
   lines `TITLE`.
5. A session that changed its kind (Discuss to Design or back), if one happened.
6. A button question answered from the phone: its count in the title, set and cleared.
7. PC Service's first built-in auto compact (`compact_boundary`, `"trigger":"auto"`) and that its phone entry stayed.

## Wanted

- Per item: seen and works, seen and broken, or not happened yet; with the source (file, time).
- Works: the item leaves BACKLOG.md and the feature file keeps no «not tested live» note about it. Broken: the item
  becomes a defect with what was seen; a fix of a few lines is made here, a larger one is left for the Lead. Not happened
  yet: the item stays as it is.
- Other projects' files are only read.

## Success criterion

Each of the seven has one of the three verdicts with its source.

## Limit

The reading of long transcripts goes to cheap helpers (sonnet or haiku), one per item at most.

## Result (2026-12-18, times local)

| # | Verdict | Source |
|---|---|---|
| 1 | Broken in part. Every «Пофіксив» came with its shot, and the hook sent back no reply. «Беру айтем» came at the start for 1 item of 5: twice it was missing, twice it came after the fix. Now a defect in BACKLOG.md; not fixed here. | Zhratva transcripts `235505e5` (16:13, 16:23), `ec5f44b9` (18:04, 18:41, 18:47), `8b2fe252` (19:08) |
| 2 | Broken, fixed in dev-kit 0.1.295. Shell waits fit (said ~1 min, real 71 s; ~2 min, 146 s). Helper waits were said 2-16 times too long (~5 min, real 52 s; ~3 min, real 11 s). Cause: the hint and the store counted a helper as a background run only with `run_in_background`, and on 2026-12-18 only 7 of 313 helper calls had it. The live look after the fix stays in BACKLOG.md. | Zhratva transcripts of 2026-12-18 (`f420e14a`, `88ee456b`, `ec5f44b9`); store, `tool_calls` |
| 3 | Half seen. Three ГОТОВО sent within the talk window were merged in 10-13 s. The one line «**Злито:**» was not needed yet: each time the talk had ended before the Lead wrote. No new sign of the three doubts was looked for beyond these letters. | mailbox letters of 2026-12-13 13:11 and 15:51, 2026-12-17 23:09, with the Leads' transcripts |
| 4 | `(M)` works: set at 16:51 on «Factorio сервер з'єднання» (opened in the desktop app), still the title on the server at about 19:15. The phone's screen itself was not looked at. `(!?)`: not happened yet. | `servers.log`, `TITLE` 16:51:13; the sessions API, read only |
| 5 | Not happened since the rule (15:36). One change before it, at 15:08: the new «Design:» chat picked up the talk, the old one ended with the new one's name and no link. | Zhratva transcripts `885ab42f`, `f420e14a` |
| 6 | Not happened yet: no button question since the present marks started (16:51). Two earlier that day (11:31, 14:53) ran under the first version. | store, `tool_calls`; `title-count/since` |
| 7 | Not happened yet: no automatic compact in PC Service's transcripts. | store, `system_records`, home folder project |

Checks: the two new tests in `tools/tests/test_wait_hint.py`; the hint read from the real store for Zhratva's designer
gives «зазвичай 29 с».
The whole suite (`tools/run-tests.py`), lint and the docs check pass.

Spend: ~0.2% of the weekly limit, estimate; API: 0 USD
