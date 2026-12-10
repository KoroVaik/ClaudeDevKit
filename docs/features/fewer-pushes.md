# Fewer pushes

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
You get one «сесія чекає» push per wait, not two. Owner, 2026-12-08: «Їх треба зменшить, бо надто часто».

## Rules
- A «Discuss:» or «Interaction:» session that waits on you pushes you itself after 40 minutes of your silence:
  `чекаю на тебе` (the phone titles it with the session name). Your message cancels it.
- The Lead pushes for such a session only when the session's own push failed (the push call returned an error):
  `«<session name>» чекає 40 хв - кеш згорить за ~20 хв`. A push skipped because you are at the screen
  or because pushes are off counts as sent. Owner: «Сесії пушать, а лід тіки коли сесії не змогли».
- Other sessions that wait on you keep the Lead's reminder after 20 minutes; critical pushes («N питання чекає на
  тебе», a crash) stay as they were.
- «Без змін» after a push stays. Owner: «Прибрати Без змін не вийде гадаю».

Rules for the agents: `plugins/dev-kit/skills/project-lead/SKILL.md`, "Reminder push" and "Start a «Discuss:» session";
the `ПУШ` kind in `plugins/dev-kit/messages.md`.
