# Discuss: how often the retro runs

Owner, 2026-12-30: «Запусти дискашн по першому питанню.» The first question was: «Рідше ретро: 4 грудня ти просив часті ретро, але вони з'їдають ~6%
тижневого ліміту; рідше - повторні помилки агентів виправляться пізніше. Запускати ретро не частіше ніж раз на 3 дні, термінове одразу, і повернути ~3,5% ліміту?»
He has not said yes or no to it.

## Links

- The count and the proposal, step 1: [cheaper-upkeep.md](cheaper-upkeep.md), «Proposal»; the finding: [What upkeep costs](../docs/findings/upkeep-cost.md).
- The feature and his words of 2026-12-04 («Раз на тиждень це дуже рідко»): [Fix agent problems in the retro](../docs/features/fix-agent-problems-in-the-retro.md).
- What the retro is meant to become: [The retro finds patterns](../docs/features/retro-finds-patterns.md), [discuss-retro-architecture.md](discuss-retro-architecture.md).
- What makes a retro due today: `plugins/rules-kit/scripts/retro.py` (`DUE_MESSAGES`, `DUE_DAYS`, the docstring's "Due").

## Success criterion

- The owner decided how often the retro runs and what goes at once; it is built, tested and in the docs, or he chose to leave it as it is.
- The other four steps of the proposal are not in this talk: the Lead asks them.

## Owner's approval

1. Rule edits without him (2026-12-30). His words: «Блін, ну це печально, що мене всюди воно питає про ці правила, бо я все рівно все це опрулю і особо не заморачуюсь»; then «Так» to
   «Правила без тебе: невдала правка може прожити кілька днів, поки її помітиш ти або ретро. Записати правило, що правки правил схвалює окремий помічник, а не ти?».
   - What he sees, the example he said yes to: on «знову забагато тексту» the session changes the rule itself and writes one line «**Правило змінено:** відповіді коротші. Не подобається -
     напиши «поверни».»
   - It holds in every session kind and for every path of a rule edit: a mistake he points out or the session notices, an idea in a talk, an entry in `IDEAS.md`, a lead's small rule edit.
     In another project an edit of a shared rule still goes to L: ClaudeDevKit, which no longer asks him.
   - The approver is independent, on another model than the writer or at least a fresh helper, looks for what is wrong with the edit, and a doubt is a reject (as `rules-kit:approver`).
   - Still asked, since they are not about the wording of rules (the session's limit, told to him): money, a loosened guard or hard ban, what he does by hand, a hard-to-undo step.
   - «поверни» reverts the edit in any session. The retro checks these edits as before, and its report shows them.
   - Why it is safe enough: in December one plain no was found among his answers to such questions; the retro has worked this way since 2026-11-24.

   - From the Lead, 2026-12-30: nobody else edits agent-kit and rules-kit now. «M: Менше службової роботи» (branch c/less-upkeep; may be messaged) edits project-lead/SKILL.md
     («Wake-up», «Acceptance and merge»), project-lead/background.md, manager/SKILL.md, maintain-project-docs/SKILL.md, docs_weekly.py, sessions.py and
     docs/features/fix-agent-problems-in-the-retro.md: keep out of these until it is merged. Free for this build: small-rule-edit.md, plugin-backlog.md, «Message templates».
     Also to change: the `внутрішнє` kind of the question reader and «The reader check» (new in main today) still say a rule change is shown to him.

   How it is built (the session's choices, from a survey of every place; paths under `plugins/`):
   - **agent-kit** (base, names no add-on): `rules.md` "Rule edits" becomes: the session writes the edit, an independent approver (the one its rule-edit procedure names, else a fresh
     read-only helper, on another model where possible; short criteria in `docs/process-mistakes.md`) says approve or reject; then the line `templates.rule_changed`
     («**Правило змінено:** <що тепер інакше>. Не подобається - напиши «поверни».»). A reject: the session mends the edit once, then drops it. When he had pointed the problem out,
     the next reply says so in one line with no question («**Правило не змінено:** <причина>»); one the session found itself gets only a note in the process notes. Still asked by the old question: money, a loosened guard or hard ban (the approver's own file too), his hand work, a hard-to-undo step. Also `rules.md` lines on an idea in a
     talk about a rule, on silent edits, "Process mistakes", the forms table; `README.md`.
   - He does not wait for the approver: a reply that admits a mistake has the mistake line, the cause and the grey line of the running edit; the changed-rule line comes in the turn
     the approver's result starts, once the edit is on main (point «Landing» below). `hooks/mistake-form.py` takes any of: the changed-rule line, the passed-on line (`rule_passed`, now in every session: an edit that belongs to another project),
     a grey running line, or the old question.
   - **rules-kit**: `edit-rules` step 3 (the approver in place of his yes; step 6's reviewer and the approver are one run: `agents/approver.md`, widened to take a case, the idea line and
     the diff in place of an item file, and to reject what is still asked). `--asked` stays for an edit his own remark caused (his words of 2026-12-25: such a change is not in the report);
     an edit a session found itself is in the report.
   - **«поверни»**: a new owner mode of `rules-kit revert`: restores only the rule files of that edit, final status, no second try, no «бо не спрацювала»; run by the session he says it in,
     in its worktree; for a shared rule in another project it is passed to L: ClaudeDevKit. `rules-kit list` shows session edits too, so the key can be found.
   - **dev-kit**: `small-rule-edit.md`, `plugin-backlog.md` (a rule entry is approved the same way, an idea for a feature still goes to him), "Message templates" and "The question window" of
     `project-lead/SKILL.md`, `hooks/lead-reply-form.py` (accepts the changed-rule line), `documentation` "Agent rules", the question reader's `внутрішнє`; `manager/SKILL.md` and
     `maintain-project-docs/SKILL.md` only after c/less-upkeep is merged.
   - **Landing**: the line is shown only when the rule is in force: on main (the global folder: once committed). A session with its own branch puts the edit in its own small commit, which
     lands at once by the project's usual merge, not with the task. A session does not close while a rule edit runs.
   - **«поверни», exactly**: undo only this edit's own hunks (reverse-apply the patch; today's `restore_before` in `rules-kit/scripts/fixes.py` puts whole files back and would wipe later
     edits). On a conflict the session takes the change out by hand and the approver checks it. A plugin gets a new version. Which edit: in the session that showed the line, the last one
     shown; elsewhere the latest that fits his words, else the latest shown to him. The reply names it, «**Повернуто:** <що>», and never asks which. With no rules-kit or no record: a reverse
     edit from git; outside git the old text is kept in the process notes.
   - **Sessions that ask nobody** (M, C, Docs): the idea still goes to their Lead, who edits without asking. «Retro:» keeps its own way.
   - **Passed-on edits**: L: ClaudeDevKit builds a rule entry of `IDEAS.md` when it finds it and puts the changed-rule line in its next ordinary message, never in one of its own; it also
     checks the file at each wake-up (that place of `project-lead/SKILL.md` waits for c/less-upkeep).
   - **Report**: only edits a session found itself. `--asked` now means: caused by his remark and shown to him in the changed-rule line. The retro checks both kinds.
   - Two more places that ask him today: `project-lead/discuss.md`, "The talk" (only his own work stays asked); `edit-rules` step 2, "Conflicts" (the approver settles which rule wins).
   - **Model**: a session's edit gets the approver on sonnet (its writer is Opus; cheaper); the retro keeps opus. Its test "a doubt is a reject" for edits of how sessions talk to him must
     not stop an edit his own words asked for: try it on five past edits he approved.
   - **A mixed edit** is split: the wording part lands, only the part still asked is asked. In doubt whether it loosens a guard, it does.
   - The repo's `CLAUDE.md` and `IDEAS.md` heads, the global `agent-kit.json` (Ukrainian template), product docs (`global-rules-plugin`, `one-look-for-service-lines`, `lead-messages-to-the-owner`,
     `hand-work-to-the-project-lead`, `fix-agent-problems-in-the-retro` after the merge), tests, versions with release marks.

Not agreed yet: the split of the retro (below).

2. The retro in parts (2026-12-30). His request, which is the yes: «треба знайти якусь оцю золоту середину, щоб не запускати кожні 3 дні ретро на всіх проєктах, бо це дійсно дуже дорого. А
   запускати тільки ретро там, де це дійсно потрібно. Або якщо це дешево, то запускати постійно. Тобто якось треба поділити ретро на якісь частини логічні»; asked for a yes to the
   design below he wrote «А чому ти мене це питаєш?»: the design is the session's to settle. Told to him, no objection: part of the fixes come some days later, his complaints in a chat are
   still fixed at once by the session itself. Figures: [What each part of the retro costs and gives](../docs/findings/retro-parts-cost-and-yield.md).
   - **Daily, every project, every session**: the script signs (as now) and the Haiku reader over all new messages of his, started by a script with no «Retro:» session around it. Each find is
     recorded with a level and matched to an open item of its set, or made a new one, by a cheap reader that gets the list of open items (a plain match of kind and place is too loose: true on
     14-15 of 23 days). About 0.05M units a project a day.
   - **The fixing run** (the «Retro:» session: causes, fixes, approver, replay) per project starts only when at least 3 days passed since its last one and one of these waits: a cause seen
     again in a second session or on a second day; a revert or a second try. With none of these it starts after 7 days if any find waits, and a project with no finds never starts it.
     The count of 100 messages and «3 days since review» stop being reasons. Critical lines go to the Lead at once, as now, with no gap.
   - **Deep reading** (letters between sessions, talks with helpers, random automatic actions, the worst conversation, whole sessions, the part reader, the spend table, repeats in old rules):
     once a week, inside a fixing run, or in one of its own when the week had none and new sessions wait. Sessions are picked by cheap signs (10 or more messages of his, or 3.45M units), plus
     random calm ones, more than now per run since the runs are fewer: a check is never dropped only because no problem showed (his words of 2026-12-24).
   - **Checks of rule edits**: all are still checked (his «абсолютно всі»), but by a script first (did the problem of that kind and place return); the reviewer gets only the edits whose
     problem returned, plus a small random sample. An edit with 10 later sessions and no return is closed as worked. The list of waiting ones (over 500 in ClaudeDevKit) shrinks by this rule.
   - **Claude news** keep their promise of a day: the facts keeper gets its own small daily start, only when there is a new line.
   - The skill's step order, `rules-kit due`, `deep-cost`, the Lead's part and the feature file change with it; the file is held by c/less-upkeep until its merge.
   Settled after the check against the talk and the code (these win over the lines above where they differ):
   - **A find** is a new line of any source, script signs included, that no fixing run has looked at. `low` and `hint` never start a run; an item already looked at and left `waiting` counts only
     when seen again. The weekly deep reading starts in every retro project with new sessions, also with no finds; it is then a reading run and fixes only what meets the conditions.
   - **Letters between sessions**: all of them are still read, none picked, in every fixing run and at least weekly (his words of 2026-12-04; they cost little). Picking by signs is only for
     whole sessions. Per weekly run: talks with helpers 40 returned and 20 random, random actions 4 of each kind, whole sessions 3 of each of the four kinds, one of them calm.
   - **Whose rule**: the daily matching reader also names the owning set. It gets the open items of the project's own set, `global` and the plugin sets, and the find is recorded there, so the
     same cause from two projects meets. The part reader for packets of `message-finds` runs daily; only that of `rules-kit parts` is weekly.
   - **Urgent**: the matching reader marks lost or blocked work, and one cause twice in a day; such a line is recorded with `--critical` and goes to the Lead at once.
   - **«поверни»** never waits for a run: point 1 does it at once; `revert-request` stays as a fallback with no gap. «A revert» in the conditions means a retro fix that did not work.
   - **State**: `owner_read_at` with its own cursor (daily), `last_review` (fixing run), `deep_read_at` with the cursor of letters, helper talks, `auto-picks` and `spend-table`. The daily job never
     calls `done` (it would move every cursor and stamp the review). It keeps the levels per message; `talk-scores` runs weekly over the kept levels. `retro_due`, which holds the docs session
     (`docs_weekly.py`), is true only when a run may really start.
   - **How Haiku is started**: detached after the daily scan, outside its lock, as `claude_benefits.ask_model` does it (`claude -p --no-session-persistence --model haiku --safe-mode --tools ""`,
     the API key removed): the batch goes in as text, the model is passed (the agent file says opus), `autostart_stopped()` is kept. One run per project a day; its tokens go into the store
     as retro spend. A failed or malformed batch does not move the cursor and is read again the next day.
   - **Edit checks**: an edit of another session has no problem place today (635 wait, none has one), so silence proves nothing. `edit-rules` records the kind and place from now on; the script
     closes an edit as worked only with a place, 10 later sessions of its set, no return and no `not better` figure. An edit with no place gets the honest status `closed-unchecked`, except a random
     10 per weekly run, which the reviewer reads, also for `needless` and for clashes. He was told that this check of everything is the weak spot, and called a check of every item too dear.
     What the script closes, and the backlog at the first run, is not in his report and makes no `report` due. The retro's own fixes are checked as now.
   - **Every fixing run** also does: the store's repeat query, `sweep`, `link` with `unbuilt:`, items of kind `docs run` and `repeat`, experiment results, `spend sign` and `weak code spot`,
     process notes, titles and report texts. Daily by script: `expire` and the script part of `check`. `deep-cost` counts weekly runs.
   - **Claude news**: `rules-kit due` gives a reason `news`; the Lead of ClaudeDevKit starts one Sonnet session that does the facts part of today's step 4 whole and hands in a branch; `facts
     changed` finds go to the next fixing run.
   - Order: after point 1 lands, since both change `revert`, `edit-rules` and the approver; and after c/less-upkeep. Recount the expected units once the numbers above are in.
   - Expected: about 28M units a week in place of 60M (2.5% of the present limit, 3.8% of the one from 2027-01-04); late fixes 2 days at the median, 6 at worst.
   - Check two weeks after it lands, from the store: units a week, the delay of fixes, finds of deep reading in calm sessions. Over 35M a week, or a find he had to repeat himself because the
     run had not come yet: the starting conditions are looked at again.

## State

Talk closed 2026-12-30 on his «Okay» to «Це все, що хотів обговорити?». Point 1 is built by «M: Правила без питань» (plans/rules-no-ask.md); point 2 is handed to the Lead for a Manager
after point 1 and c/less-upkeep are merged.

## Facts found for the talk

- The example shown: Job, lessons for the Google interview (item `Job/explanation-without-scheme`). Explanations came as plain words; seen 12-14 and 12-16, fixed 12-16; on the
  night of 12-17 he wrote «Ні, поки я не розумію. Ти мене тільки заплутав»; the retro of 12-17 evening reverted the fix and had a wider one made the same evening; checked as
  worked 12-30. With 3 days between runs the second fix would have come about 12-19, not 12-17.
- What makes a retro due (`retro_items.py`, `retro_reasons`): 100 messages or 3 days with no wait; else, 20 hours after the last run, 5 finding lines, a Claude news line, a revert
  request or a second try. A step of 3 days must say what each of these does.
- Critical lines start no retro even now: the Lead gives them to a helper at once. So "urgent at once" stays with no work.
- A loss the proposal did not name: some reading is a fixed number per run (up to 20 returned talks with helpers and 10 random ones, 2 random actions of each automatic kind, 2 whole
  sessions of each of the four kinds, the worst conversation of each kind). With 9 runs of 32 left it falls about 3.5 times, unless the numbers per run grow, which costs some of the saving.
  All owner messages are still read.
- To settle if he says yes: his «поверни» and the promise that Claude news are read within a day (`docs/features/claude-updates-news.md`).
- Owner, 2026-12-30, before answering the first question: «А як думаєш, чи правильно у нас ретро побудований процес?» Counted for it (item files of `~/.claude/rules-kit/sets`,
  the store, 37 runs since 12-16 15:00 UTC):
  - The retro's own fixes: 8 needed a revert or a second try, so checking them pays. Rule edits of other sessions (`check-*`, `edit-*`): 789 items, 146 with a verdict (144 worked,
    2 needless, both already gone from main), 0 reverted; the rest wait and are listed again in each run. Weak spot: a "did not work" there becomes a new finding, not a mark, so
    such cases may be missed by this count.
  - Units: main session 44.1M, rule-reviewer 45.2M (finds causes and checks edits in one run, so the check's own cost is not split), readers 20.7M, approver and replay 9.0M.
  - The five runs of 12-30 landed no rule fix; what came out are tasks. Of 95 handed items since 12-16, 18 are repairs of the retro's and spend signs' own counting.
- Owner, 2026-12-30, on both questions (at most once in 3 days; other sessions' edits checked only on a return): not taken as they stand. «треба подумати, як зробити це більш
  гнучко»: a run every day with every check is reliable but «коштуватиме цілу купу токенів, тому поганий варіант»; only on the most suspicious sessions (he wrote a lot, asked a lot,
  swore) loses «купа того, що могло згубитися в нормальних сесіях». «Треба знайти якусь оцю золоту середину, щоб не запускати кожні 3 дні ретро на всіх проєктах, бо це дійсно дуже
  дорого. А запускати тільки ретро там, де це дійсно потрібно. Або якщо це дешево, то запускати постійно. Тобто якось треба поділити ретро на якісь частини логічні, зрозуміти, скільки що
  коштує зазвичай. І зрозуміти, що коли варто запускати. Вже статистики достатньо назбиралось. Тому можеш запускати ще саб-агента, щоб він сам подумав.»
  Done for it: the cost of each part, what each part gave, then an independent design by a helper.
- Counted for it and tested on the past by an independent helper: [What each part of the retro costs and gives](../docs/findings/retro-parts-cost-and-yield.md).
- The first form of the design (point 2 of the approval is the valid one):
  1. Daily, every session: the script signs, and the Haiku reader of his messages, started by a script with no retro session around it.
  2. The expensive part (main session, reviewer, fixes) per project: at least 3 days since the last one, and a cause seen again, an urgent one, his «поверни» or a second try.
     Ceiling: 7 days when any find waits (55 of 102 landed fixes had one sighting only). Critical lines go through the Lead at once, as now.
  3. Deep reading (session letters, talks with helpers, random actions, worst conversation, whole sessions, part reader, spend table, repeats in old rules): once a week, inside one of
     those runs; sessions picked by cheap signs plus random calm ones.
  4. Claude news need their own small daily start of the facts keeper, or the promise "within a day" breaks.
  5. Open, technical: how the daily part recognises the same cause with no reviewer (match by the Haiku reader to the open items; a plain match of kind and place is true on
     14-15 of 23 days). Open, his: checks of other sessions' edits (his «абсолютно всі» of 12-13): a script first plus a random sample.

Spend: ~0.6% of the weekly limit, estimate; API: 0 USD.
