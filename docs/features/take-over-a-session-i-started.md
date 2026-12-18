# Take over a session I started

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
A session you started yourself can become one of the project lead's: the lead watches its work and its
end, and you keep talking to the session directly.

## Rules
### The Lead asks before it takes a session over
At each message to you the Lead looks for sessions you started that it has not offered yet. Each one becomes one
question in its queue, «Взяти «<name>» під керування?», asked once; a «ні» is recorded and never asked again. Only
after your «так» does the Lead register it (`dev-kit-sessions add --owner`); it sends the session no message, and
you keep talking with it. An idle session that reports finished work gets «Закрити «<name>»?» instead.

### The session knows it is watched
At each of your messages to a session the Lead took over, the session gets a short note: the Lead only
reads it, and the session ends its work with the line «**Готово:** роботу завершено». A session on main is also told to
commit its own work to main after each finished step, since the Lead does not merge it. Other sessions get
nothing. How the note is added: [hooks](../tech/hooks.md).

Known limits: the note comes only with your next message, so a session already idle at takeover may never write
«**Готово:** роботу завершено»; the Lead then shows it as waiting on you.

## Acceptance criteria
- You start a session yourself: the Lead asks once whether to take it over; after your «так» it shows up among the sessions the Lead watches.
- You write to a taken-over session on main: its note also says to commit its work to main.
- You write to a taken-over session: it gets the note about the lead and the closing line.
- You write to a session the Lead does not watch: it gets nothing extra.
- A taken-over session writes «**Готово:** роботу завершено»: the Lead sees it as finished.

## Built in
- `plugins/dev-kit/hooks/owner-session-note.py`
- `plugins/dev-kit/scripts/sessions.py`
- `plugins/dev-kit/skills/project-lead/SKILL.md`, `plugins/dev-kit/skills/project-lead/takeover.md`
- `tools/tests/test_owner_session_note.py`
