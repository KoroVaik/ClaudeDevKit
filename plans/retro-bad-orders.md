# The retro marks bad orders between sessions

Handed over by «Discuss: Увесь беклог» (its plan `plans/discuss-backlog.md`, point 3, on branch `c/discuss-backlog`), 2026-12-24. Feature:
[Fix agent problems in the retro](../docs/features/fix-agent-problems-in-the-retro.md). When built, the entry «Retro reviews every kind of talk» in
`IDEAS.md` is settled by it (the talk may remove it on its own branch: check main first).


Owner, 2026-12-24: «Так» to "teach the retro to notice unclear, incomplete and changed orders between sessions, without scoring
whole conversations". From his idea of 2026-12-07: «треба буде оформити розгляд проблем при спілкуванні між сесіями, при
спілкуванні сесій з помічниками, тобто для всіх видів спілкування».

What he gets: an order from one session to another that was unclear, lacked a fact the receiver needed, or was replaced soon
after goes into the retro as any other found problem.

How (technical, settled by the session):

- `plugins/rules-kit/agents/message-reader.md`, "Sends batch", gets three kinds next to today's needless letters and wrong
  waits: `unclear order` (the receiver asked back or did another thing), `missing fact` (an order or answer left out a fact or
  a ban the receiver then ran into), `reversed order` (the sender replaced or took back its order after work on it could have
  started). An order changed because the owner said something new in between counts only if the sender gave it while its own
  question to him on that point was still open. Each kind is judged from the next messages of the pair, with a quote.
- The kinds are named wherever the answer lines are parsed, counted or listed; check `scripts/retro_messages.py`, `retro.py`
  and `docs/features/fix-agent-problems-in-the-retro.md`.
- No score of whole session-to-session talks. A session's briefs to its helpers and their reports stay unread: no loss there
  was seen, and coder briefs were not in the sample.

Success: a rerun of the reader on the sends batch of 2026-12-23 that held the case below marks the replaced order and gives no
false mark on the owner-caused change of the same day («do not build it», then «Build it in this same branch»).

Checked on one day of `L: ClaudeDevKit` and one task session (2026-12-23, times UTC): the Lead replaced an order after 65 s
(`ce389c62` rows 1458 and 1503) when a helper on it had already started (`a387445f` row 294; that run took 194,609 tokens, partly
used later). An agreed way for PC Service's findings left out a ban in `hub.md` (`a387445f` row 599, `ce389c62` row 1699) and
cost two Critical review finds. The retro had read both letters of the first case and marked neither. One day gives no rate;
the second case may not show in the letters alone.

Status: not started.
