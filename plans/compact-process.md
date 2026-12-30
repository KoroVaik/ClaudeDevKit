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

## Reported causes, to check

- `FILL self` waits for the answer to his last message and 20 s more; an open question to him does not count (`session_mailbox.py`).
- After `--go` only a free session is checked, not a new message or an open question; his later messages are carried over only at a
  forced move (`watch-servers.ps1`).

## Status

- 2026-12-30: a read-only helper maps the chain, checks the case and counts how often it hurts. What the owner gets is not agreed yet:
  the Lead brings him one proposal, then a Manager builds it.
