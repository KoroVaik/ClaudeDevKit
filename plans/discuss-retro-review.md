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
- Owner, 2026-12-13 («окей»): small hidden changes are not listed; one line at the end sums them.
- Owner, 2026-12-13, on «Це все?»: «Ні», next topic: the retro handling other kinds of interaction (IDEAS.md
  «Retro reviews every kind of talk, not only talks with the owner»).
- Owner, 2026-12-13 («Так, я хочу на всі»): the retro should handle absolutely every Claude call that spends tokens:
  commands, sessions calling other sessions, scripts that start sessions or write to them, «абсолютно все, що
  витрачає токени». First step: a list of all of them.
- Inventory (helper, 2026-12-13; weights are guesses): covered - owner sessions and their subagents (scan reads
  `subagents/*.jsonl`, retro.py:150,1670), messages between sessions (`rules-kit messages`). Partly - watcher resumes
  and `claude -p` haiku wakes (pc-kit send-lib.ps1:54, watch-servers.ps1), self-push wakes (dev-kit self_push.py:170),
  context hooks add every turn, paid API calls (spend signs only), spend-kit run-reader. Not covered - «Retro:» and
  «Docs:» sessions with their opus subagents (dropped in the scan, retro.py:120; Retro is the biggest job group, 28 of
  108 sampled), custom compact / context moves. Open: whether `claude -p` wakes (no transcript) are counted at all.
- Owner, 2026-12-13: «звісно, тоді його треба додавати» - the retro's own sessions get reviewed. He doubts one skill
  and one agent can handle all kinds; asks how it is now and wants a plan of which skills and helpers handle what.
- Second opinion (opus reviewer, 2026-12-13, at the owner's ask). Its key points: split readers by the 4 analysis
  kinds, not by source (a script turns every source into one packet form); wakes, hooks, compact and API calls go to
  script token tables, a model reads only the top consumer (no wake-reader); the retro's own sessions are read by the
  next run (one-run lag) and a fix to the retro's own files always passes the approver and shows in the report; edits
  outside edit-rules are found by a script sweep; a hard per-run token cap enforced by the script; helper-reader may
  duplicate the scan, which already reads subagents; message-reader on opus may be enough on sonnet (guess).
- Owner, 2026-12-13: «Ну, виглядає складно, але окей» to the merged structure (approval point 8); hard to see from
  the block how it works.
- Owner, 2026-12-13 («Okay»): backlog item for a `dev-kit:second-opinion` helper started by «Друга думка».
- Owner, 2026-12-13, on «Це все?»: the Lead shows interesting changes once a week (not 2 weeks). Asks whether the
  self-check is safe from a cascade: the retro fixes itself, that makes it fix itself elsewhere, «і так до
  безкінечності».
- Owner, 2026-12-13 («окей»): the self-fix limits are left to the session (approval point 9); a problem he points at
  in chat, even by a hint, is exempt from them.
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
   «Ретро Zhratva за тиждень / 1. Кодер тепер на Sonnet замість Opus. Навіщо: коштував утричі дорожче. Ефект: ~3%
   ліміту на тиждень менше. / 2. Сесія більше не перепитує після твого «так». Лагодить: розмову з Lead. / Ціна
   ретро: 0.3% ліміту.»
2. **Interesting changes only.** The retro marks each change interesting or not. Interesting = changes what the
   owner sees or does (e.g. the format of a message after he confirms something, a question he no longer gets), or,
   under the hood, saves at least 3% of the weekly limit (an estimate by token count). A wording tweak (a dot, a
   letter, a word) or a hidden change below 3% is not listed; the report ends with one line summing those, e.g.
   «Ще 10 дрібних змін, разом ~5% ліміту» (owner, 2026-12-13: «нехай показується, це ж небагато тексту»). The offer
   (point 3) counts only interesting changes.
3. **Rare offer, per project.** Each project keeps its own report (no joint report across projects). Its Lead offers it
   at most once a week (owner, 2026-12-13; was 2 weeks), and only when there is at least one interesting change since the last offer; otherwise no
   offer. The offer line names the count and the effect, e.g. «Ретро Zhratva за тиждень: 3 зміни, ~2% ліміту на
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
7. **Fix the retro's faults.** A retro run never ends with a question to the owner in its own chat; a question it needs goes only into the Lead's question queue (as parked fixes do today, «Питання від ретро») (seen: «Запускаємо?», «merge into
   ClaudeDevKit?»); no empty runs (`has_new_sessions` counts only the project's own sessions and skips a Lead session
   made by a custom compact); `parts` gets a project filter; `talk-scores` writes the `.json` beside its packet so
   `add --packet` takes it (BACKLOG retro defects).
8. **Cover every Claude call that spends tokens, with this structure** (owner, 2026-12-13: «виглядає складно, але
   окей»; merged with an independent opus second opinion, see Talk log):
   - Collect: `retro.py collect` turns every source into one packet form: owner talks, sessions with each other,
     sessions with their helpers, background sessions including «Retro:» and «Docs:» (no longer dropped at
     retro.py:120). `retro.py pick` takes 2 sessions per analysis kind (point 4) plus the parts where a rule was edited
     in-session, under a hard token cap per run that the script enforces.
   - Skill `rules-kit:retro` only orchestrates and fixes (approver, replay as now).
   - Readers: `rules-kit:talk-reader` (sonnet) is one helper; the analysis kind of point 4 is passed in its brief and
     it reads any packet source. `rules-kit:message-reader` (messages between sessions) and `rules-kit:part-reader`
     (haiku) stay. No new reader agents.
   - Spend: wakes (`claude -p`, watcher, scheduled, self-push), hooks' per-turn context, custom compact and paid API
     calls go to a script token table; a model reads only the biggest consumer.
   - The retro's own sessions: read by the next run, in ClaudeDevKit only (one-run lag, never judged in the same run);
     a fix to the retro's own files always passes the approver and shows in the report.
   - Check items (point 5): `rules-kit:edit-rules` writes one per edit; a script sweep (git log per set, file dates
     for global files) catches edits made without it. `rules-kit:rule-reviewer` gives the verdicts, «зайва» included.
9. **No cascade of self-fixes** (owner, 2026-12-13: «обмеження, гадай, ти сам придумаєш», but they must not hold
   back real problems). A fix the retro makes to its own files on its own finding: at most one a week; the retro does
   not touch that fix again until its check verdict; a new problem of the retro caused by its own earlier self-fix is
   not fixed by the retro but becomes a question to the owner through the Lead. Exempt: a problem the owner points at
   in any chat, plainly or by a hint (his correction, «?», a puzzled remark), is fixed the usual way and does not count
   to these limits. Owner-pointed means the finding comes from an owner message that `rules-kit:message-reader` or
   `rules-kit:talk-reader` marked as a correction or puzzlement, or from the corrections log; every other finding is the
   retro's own.

## Build (M: retro build, 2026-12-13)

Spend: ~2% of the weekly limit, estimate; API: 0 USD.

Order (smallest first where independent):
1. Point 7: script faults (has_new_sessions, parts project filter, talk-scores `.json`), skill text: no question in own chat.
2. Points 1-3: `fixed` keeps what/why/effect/interesting; `report` lists changes; weekly offer only with an interesting change.
3. Point 5: check item per rule edit (edit-rules writes it; sweep catches the rest), verdict `needless` («зайва»).
4. Point 9: self-fix limits (script-enforced); retro may fix its own skill and readers (asked the Lead: loosens the
   «gates cannot edit themselves» guard; approver and replayer stay out).
5. Points 4, 8: `collect`/`pick` (4 kinds, 2 sessions each, in-session rule-edit parts, token cap), talk-reader takes
   the kind in its brief, «Retro:»/«Docs:» sessions read by the next ClaudeDevKit run, spend token table.
6. Point 6: standing cost item of the deep analysis.
7. Docs: feature, tech, PROGRESS.

Lead, 2026-12-13 (ВІДПОВІДЬ «так»): the retro may edit its own skill and readers, at most one self-fix a week, each
through the approver and shown in the report; the approver and replayer stay off limits; the point 9 exemption for
owner-pointed problems holds.

Built (all 9 points): rules-kit 0.1.29, dev-kit 0.1.245. Independent rule and code reviews done; their confident
findings fixed (self-fix limits on worktree paths, needless revert restores only rule files, report counts a session
change by its worked verdict, edit items do not make the retro due). Dry run on a copy of the real retro data:
`pick` 7 packets, ~23k tokens in 2 s; `sweep`, `report`, `spend-table`, `deep-cost` ran in 0-2 s.
Open: the first real runs of `pick` and `sweep` show whether the counts pick the right sessions.
