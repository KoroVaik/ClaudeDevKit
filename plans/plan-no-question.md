# A «Discuss:» session closes after «так» to «Це все, що хотів обговорити?», with no separate plan question

Status: started 2026-12-17 by the Lead on the owner's ask passed from Zhratva «Discuss: Пісочниця поза домом» (ДОРУЧЕННЯ).

Owner words (2026-12-17, verbatim): «передай ліду ClaudeDevKit, щоб зміст писав завжди опціонально. Тобто, ти мене запитав ось, чи ми все обговорили, я сказав так, і на цьому моменті ти вже закриваєш сесію. Навіть не так. Я сказав так, і ти пишеш оцей план і закриваєш сесію сам. Тобто не треба мене перепитувати, чи я погоджую цей план, бо я його ніколи не читаю.» Earlier in that talk he had written «не треба змісту» (dictation gave «не треба з міста писати») and the session still asked about the plan.

What changes: `plugins/dev-kit/skills/project-lead/discuss.md`, «Short plan» (and every place that rests on «так» to the plan: the Discuss first prompt text in discuss.md and SKILL.md, `messages.md` ЗАКРИТО, the Lead's merge check, «Design:» sessions in design.md if they reuse it, tests and hooks that check the plan question). New flow: after the owner's «так» to «Це все, що хотів обговорити?» (the closing check already run), the session writes the short plan as information, not a question, sends ЗАКРИТО and closes in the same turn. The «так» to the topic question is now what approves the written section. Keep the closing check before the topic question. Use rules-kit:edit-rules.

Success criterion: no rule or prompt asks «Погоджуєш план і закриваємо обговорення?» any more; a Discuss session closes on the «так» to the topic question; tests and lint green; dev-kit bumped with its release mark.
