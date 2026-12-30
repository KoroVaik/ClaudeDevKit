# The process of a custom compact in a talk with the owner

The owner's request, passed by «Discuss: Моніторинг Claude» (project MyLife), 2026-12-30:

- «А що це сесія скомпактилась без попередження?»
- «Так а що там із компактом? Ти якось це поправиш?»
- To the idea that a compact waits for 5 minutes of his silence after the warning: «Та ну, які 5 хвилин. Це багато. Тут сам процес
  просто кривий цих компактів. Передай DevKit ліду, що з цим треба буде розібратися. Ти поки нічого не чіпаєш.»

So the pause of 5 minutes is dropped, and the whole process is meant, not one pause.

## The case (session 4539b22e, 2026-12-30, as that session reported it, not checked by the Lead)

- 20:31:29 a question to him; 20:32:06 `FILL self`; 20:33:12 the one line «Кастомний компакт буде менш ніж за хвилину».
- 20:33:39 he wrote; 20:34:02 the session answered with a new question; 20:34:23 the chat was cleared. His message reached the new
  context only because the session added it to the handoff itself.

## Found (a read-only helper, 2026-12-30)

- The case is confirmed. The one-line warning came 65 s before the stop. The stop came 15 s after a new question to him.
- `FILL self` looks only at "he spoke very recently" (`session_mailbox.py:321`: 20 s after the reply); an open question does not count. After
  `--go` only "at rest" is checked (`watch-servers.ps1:4140`, `:4298`), not a finished reply or an open question.
- 71 moves of talks he typed in, 2026-12-16 to 30: a question was open at the stop in about 40 (a text heuristic); of the 18 moves for a
  full context, in 11, and in 6 of the 18 he wrote between the notice and the stop. No lost message was found. From `/clear` to the first text: median 30 s, worst 136 s.
- Defect: `_owner_text` in `session_mailbox.py` takes a mid-turn message of his only when its text is a string; since 2026-12-16, 89 of 111
  were stored as a list, so the talk gate does not see them. `Get-GoCarryOver` (`watch-servers.ps1:4314`) runs only at a forced move and
  skips mid-turn messages.
- Not checked: a message typed from the phone between the stop and the load (a throwaway session would show it).

## What the owner decided (2026-12-30)

- «ми можемо просто писати в кінці кожного повідомлення, що зараз буде компакт, типу, бо в тому моменті він тупо зверху був цей надпис, я не побачив і
  почав писати свій промпт.»
- To the Lead's idea that the compact starts only with his next message (that answer about 40 s later): «Як на мене, автоматичний компакт
  непогана штука, на що чекати 40 секунд.» So that idea is dropped: the compact of a full context in a talk stays automatic, with no wait
  for his message and no minutes of silence.

## What he gets

1. From the moment a session decides to compact until it happens, every reply ends with the notice as its very last line, below the count line
   and the grey lines. In the case it stood once, above the count line (20:33:12), and the next reply (20:34:02) had none.
2. The notice is a normal line with a bold label, not grey, at most 36 characters, in the style of agent-kit's "Message forms", and says when.
   A hook checks that it is there and last.
3. When he writes after the notice, the old chat does not answer him and then vanish 15 s later, as in the case: his message is answered once, in
   the new chat, or in the old one with the compact put off until that answer is given and read by the usual short gate. The builder picks the
   one that loses nothing and costs him the least time, and says why here.
4. A question that was open is asked again in the new chat, in full (today's rule; check that it holds).

The compact he asks for and the pause of an idle session (50 minutes) stay as they are.

## Defects to fix with it

- `_owner_text` in `session_mailbox.py` and `Get-GoCarryOver`: the messages of his stored as a list, and those written in mid-turn, are not seen ("Found" above).
- After `--go` only a running turn is rechecked: a new message of his must be seen right before the stop too.
- Check on a throwaway session what happens to a message sent between the stop and the load; a phone is not needed for a first check.

## Success criterion

- A replay of the case (20:31-20:35) and of the 18 full-context moves of 2026-12-16 to 30 shows the notice last in every reply and no answer cleared right after it was given.
- Tests cover a message as a list, one in mid-turn, one after `--go`, and the notice as the last line.
- The gap from `/clear` to the first text is not longer than now (median 30 s); an idea to shorten it (the handoff loaded by a start hook) may be tried, not required.

## State

- 2026-12-30: handed to a Manager.
- 2026-12-30: built on `c/compact-talk`. Item 3, the pick: his message after the notice is answered in the old chat (sooner than about
  40 s of a compact) and the move waits until the answer is read, 20-60 s by its length; the plain 20 s gate would have cleared the case's
  answer only 5 s later than it was. A message during the clear itself is held and answered in the new chat.
- Replay, 19 full-context moves of 2026-12-18 to 30 found in transcripts (2 more had no go to read): the old stops came before the reply
  could be read in 14, the new ones in 0. None of the 21 replies after a go carried the new notice, so the hook would send each back. In the
  case, the new gate would have stopped at 20:33:37, 2 s before his message, which would then be held for the new chat.
- Throwaway session (haiku, branch hooks, own state folder): the notice stood last at the first try; a message sent between the clear and
  the load was held, then quoted and answered once in the new chat, and the open question was asked again in full. Not checked: the same
  message typed from the phone.
- Review (dev-kit:reviewer): 4 problems, all fixed. Approver: 2 rejects; the second only on the Lead's part of the rule, so a Lead keeps its old
  line «Перезапуск: кастомний компакт (30 с)». The rest, with the Lead's word for one more round, was approved; its two gaps are closed.
- The gap from `/clear` to the first text gets no new step; not measured live.
- Spend: ~0.5% of the weekly limit, estimate; API: 0 USD.
