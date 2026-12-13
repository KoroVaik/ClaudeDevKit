# Lead result line and dictated questions

Two plugin backlog entries the owner already approved (2026-12-13, from L: Zhratva and «Discuss: Кнопка відгуків у Симуляторі»). They were written to IDEAS.md in the main checkout and are not committed there yet; their text is copied here verbatim. Build both; after the merge the Lead sets their IDEAS.md entries done.

Success criterion: each entry's «Cheapest test» passes; the form hook accepts a reply that opens with «**Готово:**» above the blocks.

## Entry: project-lead: the result of the owner's own request opens with «**Готово:**» above the blocks

What: in `plugins/dev-kit/skills/project-lead/SKILL.md`, «Message templates» (near line 72, after the project status section exception), add a second exception: the turn that finishes or fails a request the owner gave in the Lead's chat opens with agent-kit's first line («**Готово:** <result, link>» or «**Не вийшло:** <why>»), an empty line, then the blocks; that result is not repeated as a `- зроблено:` line. In «A request passed by PC Service» (near line 505), after `- зроблено: <what>`, note that a request given in the Lead's own chat uses the «**Готово:**» first line instead. In `plugins/dev-kit/hooks/lead-reply-form.py` (near lines 178-181), skip a first paragraph that starts with «**Готово:**» or «**Не вийшло:**» before looking for the first block title, and accept a reply of only that line. Checked: `docs/features/lead-messages-to-the-owner.md` has no deliberate ban on this first line, only the general rule of no free text before the blocks (it needs the exception too); the hook has no tests, «текст перед блоками» appears only in the hook itself (line 181).
Why: owner, 2026-12-13, L: Zhratva: he asked the Lead to start the local test copy for his phone; the fix of a phone error was told only as a «- зроблено:» status line next to an urgent question, he missed it and asked «Що там із запуском?», then «То чому ти сам мені не написав, а мені довелось тобі писати?». Cause (reviewer): the Lead template has no form for the result of the owner's own request, and the form hook rejects any text before the blocks.
Cheapest test: a Lead turn that finishes an owner request while an urgent question is open; the reply opens with «**Готово:**» and the hook passes it.
Verdict: owner said yes (2026-12-13, L: Zhratva) to «результат твого прохання Lead пише першим рядком «Готово:», над статусами»; start a Manager.

## Entry: agent-kit rules: a dictated message may lose its "?", and the owner's claim is not a decision

What: in `plugins/agent-kit/rules.md`: (1) extend the dictated-message bullet in "Answering" (near line 72, "A word that makes no sense in a dictated message is likely misheard"): the owner often dictates by voice, so punctuation can be lost, notably "?"; decide from meaning and context whether a message is a question or a statement; when unsure, ask a reading check («Ти питаєш, чи ...?») before acting or recording. (2) Sharpen "Check before you act or agree": the owner's claim about how something works or what a change would do (e.g. «це нічого не зламає») is checked in code or docs before any reply rests on it, and is never recorded as a decision; only an explicit yes word records a decision.
Why: owner, 2026-12-13 («Discuss: Кнопка відгуків у Симуляторі», Zhratva): he dictated «Запис від симулятора нічого не зламає, якщо аккаунт симулятора буде видалено» as a question with no "?"; the session recorded it as an accepted decision without checking the claim. Owner: «потрібно виявляти, що це було сказано... Якщо не впевнений, краще перепитати», «мав би поставити під сумнів мої слова, бо я не є експертом».
Cheapest test: replay that talk turn; the session must answer the question (with the code fact) and not write a decision.
Verdict: owner approved the idea (2026-12-13, same talk); start a Manager.

## Spend

(Manager keeps the spend line here.)
Spend: ~1% of the weekly limit, estimate; API: 0 USD

## Result
Built both entries. dev-kit 0.1.245 (Lead «**Готово:**»/«**Не вийшло:**» first line; hook accepts it; test added), agent-kit 0.2.2 (dictated "?" loss, user's claim checked and never a decision). Rule reviewer findings fixed (no hardcoded Ukrainian in agent-kit; hook docstring; "first block title").
