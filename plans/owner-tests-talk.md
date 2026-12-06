# Talk: tests and hand steps with the owner outside the Lead's chat

Status: talk started 2026-12-06 («Discuss: Тести з тобою поза чатом Lead»).

Owner's words (2026-12-06, passed by L: Zhratva): «скажи дев кіт ліду, щоб пофіксив те що ти зараз засмічуєш чат ліда зі мною спілкуючись про задачим замість того щоб попередньо відкрити обговорення або ще якусь сесію де ми б спілкувались і тестили».
Context from L: Zhratva: it ran with the owner, in its own chat, a step-by-step phone check for «M: Старт пілоту» (a sign-in link, «+/-» steps), a hand step in Render and a talk about a push, as `dev-kit:project-lead` «Push test with the owner» and hand steps through the Lead say. The owner wants such work with him (phone tests, hand steps of a task) in a separate session the Lead opens in advance, not in the Lead's chat.

Lead's findings, checked 2026-12-06:
- A Manager answers the owner in its own chat but by rule asks him nothing (plugins/dev-kit/skills/manager/SKILL.md:25-37); every question goes through the Lead.
- Some hand steps have no task session (the Lead's own steps, a closed task's leftover step), so «the task's own chat» alone does not cover every case.
- Owner's questions in the Lead's chat: «Думаєш це покриє всі випадки? І чи сесія менеджера вміє спілкуватись зі мною?»

Success: the owner approves where phone tests and hand steps run, for every case, and the rule changes the builders need.
