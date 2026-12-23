# Two small fixes: PC Service twice in the phone list; signs dropped from a picture caption

Status: built, waits for the merge. Two independent items, one commit each.

## 1. PC Service stands twice in the phone's session list

The owner sent a screenshot of the list with two «PC Service» entries (2026-12-23 17:43, no words).

Checked by the Lead:
- After two days off the server found nothing to bring back (the ~4 h window, `plugins/dev-kit/claude-facts.md`, "A `claude
  remote-control --spawn` server brings back its sessions when started again") and pre-created an empty session
  (cse_0118yroBqdH2rkqTz5ueVKRT, 15:46). `plugins/pc-kit/hooks/hub-rules.py` kept that id in `service-session.json`.
- The old talk (cse_0118yroEBxTPQb5shq5mh72D) came back as a child of the same server at 15:56:56, when the owner wrote in
  it, and is the one he uses. Now the kept id names the empty one, so the old talk gets no PC Service rules at its start and
  scripts that send to PC Service pick the wrong session.

Wanted: after a long time off one «PC Service» stays, the talk the owner writes in; no message and no talk of his is lost.
Find the smallest place (the hook, the start script or the watcher). A session that holds an owner message is never
archived by a script. Tests with throwaway state only: the live server and both entries are not touched (the Lead asks
the owner about today's empty one).

Item 1 grew (Lead, 2026-12-23): the owner wants the cause. His words, 17:45: «Так. Але мене більше цікавить причинв проблеми,
цей сервіс постійно падає, треба це пофіксить» («Так» was to removing the empty entry; the Lead archived it). 17:49, the
success criterion: «Суть в тому що я взагалі не маю на нього увагу звертать, а сьодні і за останні тидні я хвертав увагу».
So the measure is «the owner never had to notice it», not «the server did not crash». To do: (a) after more than ~4 h off the same
talk comes back, or the new one takes over and one entry stays; (b) every time since 2026-11-25 he had to deal with PC Service,
grouped by cause with counts, each fixed (commit) or open; small open causes fixed here, a larger one goes to the Lead
as a ПИТАННЯ; (c) the archived empty session does not come back at the next server start. Live server restarts only with the
Lead's yes.

## 2. A caption with a sign the hook would drop is refused

`plugins/agent-kit/hooks/picture-caption.py` refuses a `SendUserFile` call when its caption holds a sign the hook would drop
or its font cannot draw, and names that sign, so the agent writes it as a word and sends again. Why: its `EMOJI` pattern
removes such signs without a word (all of U+2600-27BF, ✕ too): on 2026-12-23 a caption ending «з кнопкою «Підтвердити» і ✕»
reached the owner as «...«Підтвердити» і», and he asked why the text was cut off. Owner's yes, chat of L: Zhratva: «Перший,
другий так.»

Check: a caption with ✕ is refused and the reason names the sign; the same caption with the word «хрестик» passes. A rule or
doc that tells how captions work gets the change too.

## Result

(a) After more than ~4 h off Claude does not bring the talk back by itself (docs); it revives when the owner writes in it
(changelog 2.1.323: the server keeps its identity up to 30 days; seen once, 2026-12-23 15:56). Then the hook gives it
the PC Service role back and the watcher archives the empty one. Until his first message two entries stand in the list:
archiving the empty one at once could leave him with no phone entry, if the old talk did not revive (Lead agreed).
(c) An archived session is not reopened at a server start since Claude Code 2.1.348 (changelog; here 2.1.357), not tested live.

(b) What made the owner deal with PC Service since 2026-11-25: 26 incidents (+-3, own grouping), no crash of the server found.

| Cause | Times | State |
|---|---|---|
| Watcher pushes about its own delivery or lead moves | 4 | fixed: fb3ad37b, f5c822f5, e74b1b62; a failed move that heals itself is only logged now (this branch) |
| Asked him to test or decide things about itself | 4 | this branch: rule in `hub.md`, it goes to L: ClaudeDevKit |
| Extra or misnamed entries in the phone list | 3 | fixed: d886e3d1, 3c39b948; the double entry of 12-23 in this branch |
| Its own move or compact broke | 3 | fixed: c1887864, e8cfb79a, 68f9f667 |
| Sessions did not come back by themselves | 3 | fixed: e91f160e, 6549e6c1; the one of 11-25 not checked |
| Automation spent the limit, or he had to switch it off | 3 | the full stop exists (0b70ba04) |
| His request through it failed | 2 | «Максимум сесій» fixed (3c39b948); a folder with no trust: this branch, `start-session.ps1 -TrustFolder`, owner's «Так» 2026-12-23 through the Lead |
| How it talked to him (repeated or unclear questions) | 2 | covered by the two rows below and the new `hub.md` rule |
| It acted as a manager of projects | 2 | fixed: 959d43ee, b4b69828 |

Not in the count: on 2026-12-11 00:56 the Lead archived the live PC Service with test entries and its server ended; the
archive command refuses that now.

The two rule edits that waited for his yes since 12-15 (asked again 12-18):
- «PC Service starts dead Leads itself»: advice no. The watcher does it; the case of 12-15 was our own stop command
  (fixed, e91f160e), and a Lead down after the owner's full stop is down on purpose.
- «An unanswered question is not repeated in every reply»: already the rule in agent-kit ("Questions to the user").
Neither needs his answer any more.

Spend: ~0.8% of the weekly limit, estimate; API: 0 USD
