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

## Proposal (the Lead; waits for the owner's yes)

A session he talks with, whose context is full, does what an idle one does since 2026-12-24 ([the approval](compact-waits-for-owner.md)): it saves the
handoff with `--pause`, the chat and the open question stay, his next message starts the compact and is answered in the new chat. Costs: that
answer comes about 40 s later, and the pause line shows in the middle of a talk. A compact he asks for stays as it is.

Owner, 2026-12-30, to the first wording: «Перше, дивись, ми можемо просто писати в кінці кожного повідомлення, що зараз буде компакт, типу,
бо в тому моменті він тупо зверху був цей надпис, я не побачив і почав писати свій промпт.» Checked in the transcript: the notice stood once,
above the count line (20:33:12), and the next reply (20:34:02) had none. So the notice is the last line of every reply from the save to the
compact, below the count line. The Lead asked him again on the second half (the start only from his message).

With any answer: fix the defect above, and check a new message before the stop, not only a running turn.

Weighed and not proposed: the leads' "quiet" check (its window is the 5 minutes he refused, and an open question may block it for
hours); a higher fill limit (only delays the same cut); the built-in compact (no exact notes, may fire in mid-turn); loading the
handoff by a start hook to shorten the gap (an untested idea; the builder may try it).
