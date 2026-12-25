# A Manager's chat asks the owner nothing, also after a mistake

Status: started 2026-12-25 by the Lead.

The owner, 2026-12-25, with a screenshot of «(1) M: Вікна гри не вилазять наперед»: «Чому ця сесія була українською, хоча вона
системна, тобто я з нею не взаємодію. І чому вона задає мені питання якісь?»

Cause (checked in the transcript of Prishch session 23e1b0c1, 2026-12-25 00:13:27-00:13:41 UTC): the Manager admitted a mistake in its own chat
(«**Помилка:** ...») and sent its Lead the rule proposal. The Stop hook `plugins/agent-kit/hooks/mistake-form.py` sent the reply
back for the missing rule-edit question, so the Manager wrote it («Записати: ...?») though `dev-kit:manager`, "A task from the project
lead", bans every question to the owner there. The hook knows no session kinds, and agent-kit's "Process mistakes" and `docs/process-mistakes.md` name no
exception for a session that reports to a lead. In the last 14 days a look by one pattern found 4 of 320 Manager sessions with such a line; not all four were read.

## What to build

- A Manager (a title of `M:`, with any mark before it) that admits a mistake writes no rule-edit question in its chat: the proposal goes to its
  Lead in the same turn, and the hook asks for that, never for the question. The same for other sessions the owner is not in («Retro:», «Docs:»), if the
  hook reaches them. Choose the way that keeps agent-kit free of dev-kit's names (`word-caps.py` already takes title prefixes from settings).
- The rules say the same as the hook, in one home each.
- Look at the other Stop hooks of agent-kit (`question-line.py`, the count line) for the same push to ask in such a session; fix it the same way.
- The language half of the owner's words is not in this task: the Lead asks him about it.

## Success criterion

- The real reply above, replayed through the hook under the Manager's title, gets no demand for a question; under a Lead's or a talk's title it still does.
- Tests, lint and docs check pass; versions and release marks are set.

## Built

- `plugins/agent-kit/scripts/session_kind.py` and the setting `no_user_title_prefixes`; `mistake-form.py` and `question-line.py` use it.
- Rules: agent-kit's `rules.md` ("Questions to the user", "Process mistakes"), `dev-kit:manager`. Reviewed by the rule reviewer; its 4 findings are fixed.

## At the merge (the Lead)

The hooks change nothing until the owner's `~/.claude/agent-kit.json` has both keys (adding them early is harmless):

- top level: `"no_user_title_prefixes": ["M:", "C:", "Retro:", "Ретро:", "Docs:", "Документація:"]`
- in `values.templates`: `"rule_passed": "**Передано:** <Lead> - <ідея правила кількома словами>"`

## Spend

~0.1% of the weekly limit, estimate; API: 0 USD.
