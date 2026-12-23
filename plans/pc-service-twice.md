# Two small fixes: PC Service twice in the phone list; signs dropped from a picture caption

Status: open. Two independent items, one commit each.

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
