# Collected defects: one talk with the owner

Owner's words (dictated, 2026-12-29): «Створиш зараз discuss SEO, який будемо розбирати всі дефекти накопичення. І це» - read by the
Lead as: a «Discuss:» session where he and the session go through all the collected defects, this one (the step notes) included.
Earlier the same day: «Окей, поки робимо тільки дефекти.»; the Lead advised to wait with the notes until the limit reset, he answered «роби зараз».

Success: each defect is fixed and proven, or dropped or put off by his word; BACKLOG.md holds none of the settled ones.

## Which defects

- The items marked `Defect` in BACKLOG.md, and other items there that describe something broken («Check live» items are checks, not defects).
- The step notes (BACKLOG.md, "a session writes the owner step notes between tool calls"). Findings below.

## The step notes: what is known (2026-12-29)

Measured by a script over 1626 transcripts of 30 days by file date, a text counted when a tool call follows it in the same turn:
- English notes per 100 tool calls: about 4.4 on 2026-12-03 to 12-17 (1396 notes), about 1 or less since 2026-12-18 (211 notes).
- The model is not the cause of the drop: claude-opus-5-5 fell from 5.1 (Claude Code 2.1.348) to 0.8 (2.1.353) before claude-opus-5-6 came on 12-23.
- The drop falls on the days of the service-line rules (12-17 18:16 «One look for service lines», 12-18 the count line) and of Claude Code
  2.1.352: neither is proven as the cause.
- About 27% of the English notes (57 of 211 since 12-18; 378 of 1396 before) came right after the host's reminder «The user hasn't heard
  from you in a while», recorded as the attachment `silent_turn_reminder`. The 3 notes he complained about (84cc91ce) came with no reminder.
- Claude Code 2.1.358 holds the env names `CLAUDE_CODE_SILENT_TURN_REMINDER_SECONDS`, `_TEXT` and `_TURNS`; what they accept is not tested.
- Some counted sessions work alone and may write English (since dev-kit 0.1.352), so the real number is lower.

Open with him: turn the reminder off (or change its text) for all sessions as a first step? He said «Думаю, що це пофіксить проблему.»;
the Lead answered that it covers about a quarter. He has not said yes.

Spend: subscription only, no API.

## The talk (2026-12-29)

Correction: in the sessions the owner talks with, 2026-12-18 to 29, there were 199 free notes; 74 came right after the host's reminder
(almost all Ukrainian, 1 English of 60), 56 more within 30 minutes of an earlier note of the same session. The "quarter" above counted
sessions he never writes in.

- Dropped: hiding notes with a `MessageDisplay` hook. It works in the terminal only; the desktop Claude app shows the original (he looked).
- Dropped by him: a corrected line written after a note («лишній рядок – це погано»).
- Dropped by him: a reminder with each of his messages (it fills the context).

### Owner's approval

- Turn off the host's reminder about silence for all sessions («перше згоден»). Done: `CLAUDE_CODE_SILENT_TURN_REMINDER_SECONDS` = 999999 in
  `~/.claude/settings.json`; two trial pairs of 16 calls gave 0 reminders with it and 2 without. A running session keeps the old value until it restarts.
- Long work opens with one line on the whole task and its time, then silence until the result; the reminder comes only after a step note,
  with his next message («Ага, окей. Добре, нехай буде так.»). Built: `step-notes.py`, agent-kit 0.2.67.
- A count of what he sees covers only the sessions he writes in («Два так»). Built: agent-kit 0.2.66.

- The sessions he talks with stay open, also in the token-saving mode («повинні бути мені доступні»); the memory push comes at once when 5 sessions wait and
  counts the open ones. Built: pc-kit 0.1.119.
- In the token-saving mode the Lead asks before large work: now or after the reset («Так, звісно.»). Built: dev-kit 0.1.369.

### The look of chat text

Moved on his word (2026-12-29) to the talk «Discuss: Вигляд тексту в чаті», `plans/chat-text-look.md` on the branch c/chat-look. The rule edit he asked
for (no pile of open questions while one thing is tried) goes with it.
