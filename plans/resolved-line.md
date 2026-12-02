# A resolved question is one line

Owner, via L: Job, 2026-12-02: «краше писати: немає рекомендації - вирішено», then «якось так багато лишніх слів, скажи дев кіт ліду щоб вирішив нарешті цю проблему для вирішених айтемів»; «так» (L: ClaudeDevKit, 2026-12-02) to «Показувати вирішене питання одним рядком «✅ Вирішено: <що саме>», без причини й поради? (твоє «так» його закриває, «ні» повертає питання)».

The queue item keeps its full text; only the shown form changes. The reader check is skipped for the new line. A window with only resolved items ends with «Закриваємо вирішене?» (also the second line of its no-change reply); a mixed window keeps «Приймаєш мої поради до обох?».

Places (a reviewer's sweep, line numbers of 0.1.163, verify): `plugins/dev-kit/skills/project-lead/SKILL.md` 61-67, 95-97, ~144 (example), 213-217, 228-234, 334; `docs/features/lead-messages-to-the-owner.md` 22-23, 38-39, 49-50, 137; `docs/features/hand-work-to-the-project-lead.md` 35; `plugins/dev-kit/skills/documentation/SKILL.md` 106; `plugins/dev-kit/hooks/lead-reply-form.py` 30-31 (EXACT_TEXTS); `tools/tests/test_lead_reply_form.py`. The owner's 2026-11-26 decision («в пораді ... по такій то причині») is replaced only in its reason part.

Second defect, the same hook: on 2026-12-02 in L: ClaudeDevKit a turn that began with an event and held the required launch line («помічник: ... · модель: ...», owner's global rules) before the window was refused as «текст перед блоками», though the last message was only the window in the form. Find whether the launch line is the cause (transcript of session 52220472 in `~/.claude/projects/C--Users-korov-MyRepositories-ClaudeDevKit`, the last two Stop-hook blocks of that day); if so, the hook lets the launch lines («помічник:» / «сесія:») through. Clash: the rule that demands the launch line wins.

Success: the new form passes the hook and the tests, the old `✅ Вирішено, закрити?` is named nowhere as the current form, a launch line in an event turn is not refused (a test).
