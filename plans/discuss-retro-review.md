# Discuss: review of the retro and its notifications

Status: talk started 2026-12-11.

## Owner's words (2026-12-11, Lead chat)

«Запусти обговорення, проведемо ретроспективу ретрофункціональності і нотифікації про них. Коротше, все, що стосується ретро, треба проаналізувати і зрозуміти, що можна покращити і так далі.»

## Scope

Everything about the retro: how it starts and runs (rules-kit retro skill, `rules-kit due` / `start`), what it fixes and how
its fixes are checked and reverted, its cost, its report and the report offer in the Lead's question window, and the
owner notifications about it. Goal: find what to improve; agree it with the owner.

Where it lives: plugins/rules-kit/skills/retro/SKILL.md, plugins/rules-kit/scripts/retro.py and fixes.py,
docs/features/fix-agent-problems-in-the-retro.md, plans/retro-report-talk.md, the retro part of
plugins/dev-kit/skills/project-lead/SKILL.md («Background sessions and add-on duties»).

Latest run (2026-12-11, Retro: ClaudeDevKit): 1 fix, 1 backlog defect; two earlier fixes did not work; a report offer
«Показати звіт ретро? 12.2% ліміту, 2 цікаві випадки» waits in the Lead's window; report file
C:/Users/korov/.claude/jobs/e173b177/tmp/retro-report.md.

## Talk log

- Helpers' review (2026-12-11): the retro fixes few rules itself (ledger: ~70 handed as tasks, 8 fixed, 12 expired);
  some runs end blocked with a stray owner question; the offer's percent is the whole project's weekly spend, not the
  retro's cost; the report is a table of 10 problems all «ще не виправлено».
- Owner, 2026-12-12: the notification is not informative: many small numbers and item names that mean nothing out of
  context, and he does not care about those items. The report must show what was improved: which change was made,
  why, and how much it may save or which mechanic it fixes. Retro fixes not only limit spend but the logic of
  skills, agents and their interaction, and will cover more; show that too. A short summary of what changed, what
  was fixed, what was eating the limit. «Не треба перечисляти весь смітник.»
- Owner, 2026-12-12 («окей»): the report also shows changes other sessions made from the retro's handed findings.
- Owner, 2026-12-12: the Lead offering the retro report in every project is too much: ideally no offer, or a very
  rare one (e.g. once in 2 weeks), and only when something really interesting was found. Open: exact form.
- Owner, 2026-12-12: no joint report across projects («там буде помийка», each project has its own logic); each
  project keeps its own report.
- Owner, 2026-12-12: offered only once in 2 weeks and only with an interesting change; a trivial one (a dot removed,
  a letter changed) does not count.
- Owner, 2026-12-13 («так»): interesting = a change that noticeably saves limit or changes how sessions, helpers or
  skills behave; the retro marks it itself, the owner sees only those.
- Owner, 2026-12-13: yes to a whole-session analysis that looks for how the talk could be better. Open: which
  sessions are sampled and how many; kinds of analysis, his examples: needless re-asking, too many decisions taken
  alone, too much text, and an improvement kind, not only problems: better formatting (a table, a list, even a
  generated picture where it would help).
- Owner, 2026-12-13 («Ідея непогана»): each kind of analysis picks its own sessions by a cheap count with no model
  (longest replies, most questions to him, his «не зрозумів»), 2 sessions per kind. Also: much attention to the parts
  of a session where rules were changed in the session itself, since there he explicitly pointed at a problem.
- Owner, 2026-12-13: every rule fix, absolutely all («абсолютно всі»), becomes a check item («айтем регресії»), not
  only the retro's own; the check tells whether the problem is gone, the change failed, or it was needless. Today only
  ClaudeDevKit's plugin commits get `check-<slug>` items (retro SKILL.md:171-175); verdicts are worked / did not work /
  not met yet. Proposed and accepted («Так»): every rule edit from any session of any project becomes a check item; a
  new verdict «зайва» (the situation never met in a month, or it repeats another rule), which the retro removes.
  Owner's refinement: «головне суть, щоб інтегрувати в ретро також глобальні правила, які впливають на сесії». Checked:
  the retro already reads every project's sessions for the global set (agent-kit included) and the ClaudeDevKit retro
  fixes it (feature, first rule); missing is only the check of global rule edits.
- Owner, 2026-12-13 («Так»): edits of the global rules are check items too, checked in the sessions of all projects.
- Owner, 2026-12-13 («Okay»): four kinds of whole-session analysis: 1) ask or decide alone (needless questions to him
  and decisions that should have been his); 2) how it is written (too much text; a table, list or picture would read
  better); 3) misread him, or stated a fact with no check; 4) needless work (a helper or session where a script would
  do).
- Owner, 2026-12-13: the deep whole-session analysis runs every 3 days for now (with each retro), and the retro gets
  an item of its own to judge whether these runs pay off against their cost, and whether to run them rarer.
- Owner, 2026-12-13 («Так, звичайно»): the plan also fixes the retro's faults the helpers found: runs that end with
  a question to him, empty runs (session counts across projects, a Lead session made by a custom compact), `parts`
  with no project filter, `talk-scores` with no `.json` beside its packet (BACKLOG retro defects).
- Owner, 2026-12-13: the limit bar is 3% of the weekly limit, not 1%; percent is not the best measure of interest:
  a change is interesting also when it changes what he sees (e.g. the format of a message after he confirms
  something); under the hood, the token count is the measure.
- Owner, 2026-12-12 (settled by point 4 of the approval): the reader should see what can be improved in a session, not only
  explicit problems (a question repeated often, etc.); maybe let it make changes that cut the amount of text.
  «Не певен, що це гарна ідея, але треба обдумати.»

## Owner's approval

Agreed with the owner 2026-12-12..13 (talk log above has his words). Build work for the rules-kit retro and the
dev-kit Lead:

1. **Report = changes, not findings.** The retro report of a project lists only changes made: what changed, why (the
   problem in plain words), and the effect - limit it may save (marked as an estimate) or which mechanic of a session,
   helper or skill it fixes. It includes changes other sessions made from the retro's handed findings, and rule edits
   sessions made themselves (point 5), once checked. No table of open or unfixed problems («не треба перечисляти весь
   смітник»). «Навіщо» names what was eating the limit or what broke («що витрачало купу лімітів»). It ends with the
   retro's own cost, not the project's total spend. Example:
   «Ретро Zhratva за 2 тижні / 1. Кодер тепер на Sonnet замість Opus. Навіщо: коштував утричі дорожче. Ефект: ~3%
   ліміту на тиждень менше. / 2. Сесія більше не перепитує після твого «так». Лагодить: розмову з Lead. / Ціна
   ретро: 0.3% ліміту.»
2. **Interesting changes only.** The retro marks each change interesting or not. Interesting = noticeably saves limit
   or changes how sessions, helpers or skills behave; a wording tweak (a dot, a letter, a word) is not. The report shows
   only interesting changes.
3. **Rare offer, per project.** Each project keeps its own report (no joint report across projects). Its Lead offers it
   at most once in 2 weeks, and only when there is at least one interesting change since the last offer; otherwise no
   offer. The offer line names the count and the effect, e.g. «Ретро Zhratva за 2 тижні: 3 зміни, ~2% ліміту на
   тиждень менше. Показати?» (replaces «Показати звіт ретро? 12.2% ліміту, 2 цікаві випадки» every 3 days).
4. **Whole-session analysis for improvements, not only explicit problems.** Four kinds, each its own helper read:
   1) ask or decide alone - needless questions to the owner and decisions that should have been his; 2) how it is
   written - too much text, or a table, list or generated picture would read better; 3) misread the owner, or stated a
   fact with no check; 4) needless work - a helper or session where a script would do. Each kind picks its own 2
   sessions by a cheap count with no model (e.g. longest replies for kind 2, most questions to the owner for kind 1,
   his «не зрозумів» / «?» for kind 3). Parts of a session where a rule was changed in that session (the owner pointed
   at a problem) are always taken into the sample. Findings go the usual way (item, fix through approver and replay);
   so the retro itself makes the edits, e.g. a rule that cuts reply text (the owner's open «надати агенту можливість
   вносити зміни, щоб скорочувати кількість тексту» is settled this way).
   Runs every retro (about every 3 days) for now.
5. **Every rule edit becomes a check item.** Not only the retro's own fixes and ClaudeDevKit plugin commits (today's
   `check-<slug>`, retro SKILL.md:171-175): every rule edit from any session of any project (project rules, plugin
   rules, the owner's global rules / agent-kit) becomes a check item; global-rule edits are checked in the sessions of
   all projects, and the check also looks for a clash with that project's own rules (owner: «чи ці правила не могли
   внести проблему або конфлікт»). How edits are found: every rule edit already goes through `rules-kit:edit-rules`,
   which writes the check item; a `git log` sweep of each set's files since the last review catches edits made
   without it (global files outside git: compare by file date). New verdict «зайва»: the situation never met in a month, or the edit repeats another rule; the retro
   removes such an edit (through its usual gates). A failed check of another session's edit is fixed by the retro as
   a new finding.
6. **Cost check of the deep analysis.** The retro gets a standing item of its own: judge whether the whole-session
   analysis (point 4) pays off against its cost and whether it should run rarer; its verdict goes into the report as a
   change when it changes the frequency.
7. **Fix the retro's faults.** A retro run never ends with a question to the owner (seen: «Запускаємо?», «merge into
   ClaudeDevKit?»); no empty runs (`has_new_sessions` counts only the project's own sessions and skips a Lead session
   made by a custom compact); `parts` gets a project filter; `talk-scores` writes the `.json` beside its packet so
   `add --packet` takes it (BACKLOG retro defects).
