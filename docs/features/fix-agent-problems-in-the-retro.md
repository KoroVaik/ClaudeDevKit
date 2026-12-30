# Fix agent problems in the retro

<!-- size-ok: one cycle of a problem (found, fixed, checked, reported) whose rules rest on each other; the part that changes apart is already its own feature, retro-finds-patterns.md -->

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
Each project with a lead learns from its own sessions: problems of agent work are collected with no model, a
background session reviews them with the project's rules in view, fixes the rules itself and reverts what did not
work, and asks you nothing; the Lead lists what it did when you ask. How it runs and its commands: [project lead
tools](../tech/project-lead.md).

## Rules
### The retro catches every problem of agent work, and only that
A project with a lead (its profile has a `## project-lead` section) gets its own retro for its own rules, docs
and profile (an old doc that sends agents to the wrong file is agent work and is fixed there). A bug in the
project's code (a flaky test) is not: it goes to the project as a defect and the retro stops there. A cause in a
plugin's rules (dev-kit, agent-kit, web-kit, design-kit, unity-kit, pc-kit, rules-kit, spend-kit) or in your global rules
(`C:/Users/korov/.claude/`, chat style included) is handled only by the ClaudeDevKit retro, so two projects never
fix the same thing. Projects with no lead (PC Service, KnowledgeBase, a design sandbox) have no retro of their own, but
their sessions are still read for the plugin and global sets: the talk, part and spend findings of every
transcript go to those sets, and their Claude app errors go to ClaudeDevKit ([Keep Claude app
facts](keep-claude-app-facts.md)). The retro's own «Retro:» sessions and the «Docs:» sessions are read too, by
the next ClaudeDevKit run (never by their own run), for the rules-kit and dev-kit rules.
Why: owner, 2026-11-21 and 2026-11-22: the retro fixes the problems of the projects, not only of the plugin, and
stayed in dev-kit (no separate plugin); it did not run on sessions with no dev-kit, since they would give little (the
scans of 2026-11-19..21 named only dev-kit projects). Owner, 2026-11-24: it is now its own plugin, `rules-kit` (the
plugin about rules; dev-kit, web-kit, unity-kit, pc-kit, the owner's global rules and each project's own rules
subscribe to it), reviewed from ClaudeDevKit, and the global rules are checked in the sessions of every project, those
without a lead too: «Головне це максимальна автоматизація процесу, щоб юзер не звертав уваги на процес самоаналізу
сесій»; «кожен плагін матиме свого перевіряльника доцільності його правил».

### Three layers: rules to the retro, docs to the cleanup, logic to the project
Every change of rule text is a retro item, with no exception: the retro makes the change, or it tracks one made
elsewhere (an edit a session makes after your remark or by itself is approved there by an independent helper (the approver), not by you
([What the shared rules plugin gives](global-rules-plugin.md)), is in force at once and is checked by the retro; an edit a Lead or
Manager made on its own is found by its sweep of the rule commits). Rule text is what the retro's rule sets cover:
`CLAUDE.md` files, `.claude/` rules, skills, agents, plugin rule files and rule docs, `docs/standards/`, your global
rules and agent-kit. One kind is made but not tracked: a repeat the retro found or was handed (below). The split: (1)
the retro keeps the quality of the rules, agents and skills; (2) the docs cleanup keeps each project's own
docs, their facts and everything that points somewhere (links, paths, placeholders), a broken link or path inside a
rule file included; (3) the project's logic (code, files, data, comments in code) belongs to the project's own
sessions: the cleanup never edits code, and a docs-vs-code mismatch becomes an item for a task session. In a project
with no rule subscription of its own the retro may itself change only words and sentences of its `CLAUDE.md` files and
`docs/standards/`.
Why: owner, 2026-12-13 («Discuss: Ретро і прибирання документів»): «Всі зміни в
правила - це ретро-айтеми, без виключень».

### The docs cleanup's rule findings are fixed at once
A finding of the docs cleanup that would change rule text comes to the retro as an item of the rule set that
owns the file. The retro fixes it in its next run, at most a week later, with no wait for a repeat, ahead of the weekly cap: the problem is
plain in the text. The approver and the commit still gate it, and its replay checks only that no good part
breaks (a repeat or a clash has no replay: below).
A rule file the retro may not change itself becomes a task, as for any finding.
Why: owner, 2026-12-13 («Okay»): «Знахідку прибирання в правилах ретро править одразу, без чекання на повтор».

### The retro looks for repeats in old rules
The weekly reading also searches a few old rule files, the ones no run has searched for the longest, for a rule written twice or
two rules that disagree. A find is fixed in the same run while its spend cap allows: one home keeps every detail (of
two rules that disagree, the side the text shows to be right), the other place gets a link with a few words on what is
there. One check comes before it lands, by the approver: no detail is lost and every reader still reaches the home.
There is no replay and no later check of its effect, it needs no second sighting and does not count to the weekly cap;
the same holds for a repeat or a clash the docs cleanup hands over. When the text does not show which of two rules is
right, nothing is guessed: the run's closing report asks. A file the retro may not change itself becomes a task, and
the limits on its own files hold, as for any fix.
Why: owner, 2026-12-30 («Discuss: Повтори в правилах»): «якщо знаходиться от така дублікація, там, наприклад, або
невідповідність, то це просто фікситься, там не треба саппортити цю зміну і перевіряти, чи добре вона вплинула».

### Items are local files, one per cause, one folder per rule set
Each finding becomes an item file in a local folder of the rule set it concerns (a plugin, your global rules or a
project's own rules; outside any repository, under the retro folder of the user's `.claude`). The set's subscription
file names the project whose retro handles it, the one where its files are edited (today ClaudeDevKit for the plugins
and your global rules); a run in a project handles only the sets that project reviews. Any session may add an item to
any set's folder, marked with its source; a retro may pass an item to the set's reviewer (rare).
Why: writes into a project's main checkout are blocked for the Lead, items on unmerged branches would be lost, the scan
from ClaudeDevKit would write into other repositories, and two sessions writing one shared file overwrite each other.
One folder per set and not per project: owner, 2026-11-24 («Звучить ок»): web-kit has one folder although it runs in
three projects.

### The expensive run starts only where it is needed
The retro has three parts, each with its own time. Figures: [What each part of the retro costs and
gives](../findings/retro-parts-cost-and-yield.md).
- **Every day, every project, every session**, by a script with no session around it: the signs a script finds, and a cheap model that
  reads every message you wrote. Each find gets its cause: a known one it is another case of, or a new one, and the rule set that owns
  it, so one cause met in two projects meets.
- **The fixing run** (causes, fixes, their checks) of a project starts only when 3 days passed since its last one and something needs
  it: a cause seen again in a second session or on a second day, or a retro fix that did not work. With none of these it
  starts after 7 days if any find waits. A project with no finds never starts it. An idea you added and a question of yours are kept, but
  never start a run; a cause already handed over or found to be no problem does not either.
- **The weekly reading** of what gave little but shows what no sign does: talks with helpers, automatic work, the worst conversation,
  whole sessions, spend, repeats in old rules. It goes inside a fixing run, or in a run of its own when new messages came.

Lost work, work that stands still, and one cause behind your remarks in two sessions of one day wait for no run: the project's Lead gets
them at once. Your complaint in a chat is still fixed at once by that session. The official Claude news have their own small run
([Claude updates news](claude-updates-news.md)).
Why: owner, 2026-12-30: «треба знайти якусь оцю золоту середину, щоб не запускати кожні 3 дні ретро на всіх проєктах, бо це дійсно дуже дорого. А
запускати тільки ретро там, де це дійсно потрібно. Або якщо це дешево, то запускати постійно». Before that a run started at 100 new
messages or 3 days. Accepted: part of the fixes come up to a few days later.

### Collected by hooks, started by the project's Lead
A SessionEnd hook scans the ending session's transcript; a SessionStart hook runs the full scan once a day (it
also catches sessions killed by force, which end with no event) and after it the daily read. What is due is said by
one script (`rules-kit due`, which the watcher runs and passes to the Lead) and kept in a flag file the Lead
reads when it starts. The Lead starts a background session «Retro: <project>» that ends after it reports to the Lead. An unread check of a
fix starts none by itself and is read by the next retro (it woke Leads for runs with nothing to fix).
Why: owner, 2026-11-29: each project runs its own retro; its Lead starts and closes it, since an old retro session nobody closed hung. He
chose to redesign the retro from the start, «щоб не розхльобувати існуючу кашу». A cause in a rule of another project is a critical record told to
that project's Lead, never a retro started out of turn. A fix that failed twice becomes a question in the Lead's
status, in its own section.

The daily read takes every message you wrote to a session, each with the session's reply just before it, and looks for you asking again or
saying something is wrong in any words, a session asking you again or misreading you. A message it could not read is read the next
day, or by the next run. Every message sessions sent each other is read too, none picked, in each run of the retro and at least once a week: needless ones
(a bare «ок», a repeat, the same question again, a ping a script could replace) and badly given
orders: unclear (the receiver asked back or did another thing), lacking a fact or a ban the receiver then
ran into, or replaced after work on it could have started. An order changed because you said something new counts only if
the session gave it with its own question to you on that point unanswered or just about to be asked. Each find goes the same way
as any other record. A message to another session that
does not start with its kind word, or holds only a bare «ок», is refused before it is sent.
Why: owner, 2026-12-04, «Discuss: Що пропускає ретро»: «Від юзера звісно найважливіше, бо там часто я перепитую і пишу що щось
не так»; sessions write to each other more than needed; «важливіше нічого не пропустить. Бо фолс позітіви гірші»; «Раз
на тиждень це дуже рідко. Повідомлення швидко назбируються». Why bad orders, with no score of whole talks between
sessions: owner, 2026-12-07: «треба буде оформити розгляд проблем при спілкуванні між сесіями», and his «Так» of
2026-12-24.

Recorded too: a session without result, a code file fixed for bugs three times in a month (a weak code spot, no rule
fix), and spend signs (the project's share or a helper's cost per run grew; the biggest consumer, for one saving tested
with a two-variant experiment). Why: owner, 2026-11-29: records only collect; «всеодно всі ідеї будуть проходить
повторне ревью потім».

### A fix needs a repeat
A first sighting that is not urgent waits; a fix needs the same cause in a second session or on a second day (a
lead and its own subagents are one session). Lost work and a critical token problem are urgent and fixed at once.
A cause seen once and not again in 2 weeks closes by itself. A cause that is a rule agents ignore is not reworded:
it gets another means (a hook, a check, a script), built by a task session the Lead starts. Every rule fix also removes or
merges something, so the rules do not keep growing; at most 5 fixes land per rule set a week. Why: owner,
2026-11-21: avoid fixes for problems that arose by chance and not through bad rules, skills or agents; the 2-week
expiry: owner, 2026-11-24.

### Two checks replace your yes
Each fix is approved by an independent agent on another model than the one that wrote it (the retro session is a
helper session the owner is not in, so it runs on Sonnet and the approver on Opus; a deleted rule and a change of what
the agent may change itself included), then, except a merged repeat, replayed on past session parts: it lands only if
it covers every part where the problem happened and breaks none of up to 5 parts of the same skill or agent that went
well. Each fix is its own commit. Why: owner, 2026-11-24 («Мінімізуй мою участь, я всеодно буду бездумно апрувать. Краще додай більш надійні
верифікації»). Weak spot accepted: an agent checking an agent may share its blind spots; a bad change to how
sessions talk to you shows only in chat.

### Every change is checked by later sessions and reverted when it failed
Every rule edit except a repeat the retro found or was handed, not only the retro's own fixes, is checked by reading
the sessions started after it reached main: an edit of a project's rules in that project's sessions, an edit of a
plugin or your global rules in the sessions of every project (and whether it clashes with that project's own rules).
The session that edits a rule records it, with the problem it answers when the store of records has one; the retro finds rule commits made
without that record itself. For edits of other sessions a script looks first: 10 later sessions with no return of that problem close the edit as
worked, a return gives it to the reviewer. An edit with no recorded problem cannot be judged so: each week the reviewer reads 10 random ones, the others get the honest
status «closed unchecked». What the script closes is not in your report. The retro's own fixes are all read by the reviewer. Verdicts:
worked, did not work, not met yet, or needless (its situation never met in a month, or it repeats another rule), which
the retro removes. A retro fix that did not work is reverted by the retro itself and gets one second try by other
means; after a second failure it is parked; another session's edit that did not work becomes a new finding instead. A
new problem in a file a recent fix touched is linked to that fix as a possible breakage. A refusal or a repeat at a
tool counts as the problem coming back only with the same reason or the same program, never any refusal of that tool.
Why: owner, 2026-12-13 («Discuss: Ретро і його сповіщення»): every rule fix, «абсолютно всі», becomes a check item,
global rules included. Why a script first (2026-12-30): over 600 edits waited, a reviewer read them again in each run, and reading every one is too
dear; an edit with nothing to look for would always seem to have worked.

### The retro fixes itself only within limits
The retro may fix its own skill and readers, never its approver or replay, and each such fix passes the approver and
shows in the report. A fix of its own files on its own finding: at most one a week, the next only after the last one's
verdict; a new problem its own earlier fix caused is not fixed by it but asked you through the Lead. A problem you
pointed at in any chat, plainly or by a hint, is fixed the usual way and does not count to these limits.
Why: owner, 2026-12-13: no endless cascade of the retro fixing itself, but no real problem held back.

### What you see
Nothing is asked. At most once a week, and only when an interesting change landed since the last offer, the project's
Lead offers its retro report («Ретро Zhratva за тиждень: 3 зміни, ~2% ліміту на тиждень менше. Показати?»). Each
project has its own report; there is no joint one. Until the next offer the report stays the same, and a change shows
in one report only, once, also when it was recorded for several plugins. The report is an HTML page that lists only
changes. Each has a short title with who works differently now in brackets, then «Причина» (what happened to you, in
plain words), «Рішення» (what is different now) and, when it saves limit, «Економія». A closed «Детальніше» under it
holds the real case, the change more fully, what was fixed (a skill, an agent, a command) and whether it helped. A change
recorded with no such details shows without them; the retro fills the missing texts before the report. The list includes
the edits other sessions made from the retro's findings or by themselves, once checked
(a merged repeat at once). A change that came from
your own remark or request is left out, of the count in the offer too: the session showed it to you as «**Правило змінено:** ...». Interesting means it changes
what you see or do, or saves at least 3% of the weekly limit; the rest is one line at the end («Ще 10 дрібних змін,
разом ~5% ліміту»), and the report ends with what the retro itself cost. On your ask the Lead shows what the retros
did in the last 7 days (fixed, reverted, parked, expired) as a passive list. Your «поверни ...» about a retro change, to PC Service or a lead, reverts it at the next retro run; about a rule a session
changed, it works at once in any session. Each run stops at
2% of the weekly limit and leaves the rest for the next one. Why: owner, 2026-11-24 («Мінімізуй мою участь, я всеодно буду бездумно апрувать»):
this replaces the weekly «розібрати N пунктів?» question of 2026-11-22. Why the report of changes: owner, 2026-12-12/13:
the report of problems meant nothing out of context, «не треба перечисляти весь смітник»; offered weekly, only with
an interesting change. Why this form: owner, 2026-12-18 («Discuss: Шаблон звіту ретро»): «щоб я легенько прочитав,
без отих всяких деталей», with the details in a fold under each change. Why your own changes are left out: owner, 2026-12-25: «А чому це винеслось в
ретро, хоча це я сам робив зауваження стосовно цього?»

### Token spend is counted in units and shown as ordinary items
The scan counts spend in units, not dollars (weights and the weekly limit: [token units and the weekly
limit](../findings/token-weights-and-weekly-limit.md)). A too-long main session (100+ turns) and an Opus coder
subagent (not one whose model the running experiment chose) become findings with their numbers as evidence; the retro proposes spend rules like any other, never as a
hunt for the biggest spender. A session that spent over 2% of the weekly limit in a day, or wasted over 0.5% in
it (idle wakes, cold restarts, a bloated context), is a critical token problem: `spend-kit critical` lists it and
again only after it grew 1.25 times. Smaller ones go first in the retro's list. Why: owner, 2026-11-19 and 2026-11-20:
a subscription, so money is the wrong measure; the goal is better ways of working, spend is evidence of a pattern.

Known limits: decision items that other projects' retros reuse are not built (`IDEAS.md`).

### Talks with helpers and automatic work are sampled
The weekly reading takes talks of sessions with their helpers: the order, the helper's report, what was sent back and what the
session did next. It takes up to 40 talks whose helper was sent back, the newest first, and always 20 random others, a
coder among them and the rest spread over the kinds of helper. A find is a loss that came from the talk itself: an unclear
order, a missing fact or ban, an order replaced after the launch, a report read wrong; a plain defect in a helper's work is
none. It also reads 4 random actions of each kind of work that ran with no message of yours (wakes by the Watcher, timers,
letters, ended helpers, automatic compacts, launches from scripts, scheduled runs, helpers a rule starts, the «Retro:» and «Docs:» sessions) and
asks whether each was needed. The run's closing message to the Lead says how many were read of how many, what the cap left out, and each kind's
count and cost. A task given again to a new helper gives no sign: a script cannot tell it from the parts of one job.
Why: owner, 2026-12-24: «ретро має покривати усе. І відкидати перевірку тільки за те, що проблеми не сталося, це помилка
вижившого.»

### The worst conversation of each kind is read whole
Every owner message gets one level from a Haiku reader: high (nervous or angry, a repeated request, misread), medium
(a calm «не так», disagreeing with a recommendation, «explain again», a re-asked question), low (an idea the session
could have offered), hint (a question to understand or a new direction: the session gave too little) or none. A
conversation with 5 or more of your messages scores 10 minus the points per 10 messages (3, 2, 1), at least 1; every
score is kept, and the average per session kind shows whether things get better. The weekly reading reads whole the lowest-scored conversation of each kind and finds losses the corrections missed, earlier fixes that held or broke, and where the
flow could give more. Only a loss leads to a change, and only when the same rule line shows behind a loss in a second
conversation; hint is the one improvement sign today, kept in one list for new ones.
Why: owner, 2026-12-06 and 2026-12-07: «Чи наше ретро покриває флоу в перевірки повної
сесії»; «не лікувати проблему, а покращувати існуюче», with no invented improvements.

### Whole sessions are read for what could be better
The weekly reading also reads whole sessions for four kinds of improvement, not only for explicit problems: asked you or decided
alone (a needless question, or a decision that was yours); how it is written (too much text, or a table, list or
picture would read better); misread you, or stated a fact with no check; needless work (a helper or session where a
script would do). Each kind takes its own 3 sessions: two by a cheap count with no model (most questions, longest replies, your «?» and «не зрозумів», most
launches) among those with many of your messages or a high spend, and one calm session at random; and every part where a rule was changed in its own session is read too,
since there you pointed at a problem. A token cap per run bounds the reading. Its finds become fixes the usual way, so
the retro itself may, for example, shorten replies. The retro keeps a standing check whether this reading pays off
against its cost and runs it rarer when it does not. The spend outside your talks (wakes, hooks' context,
context moves, the retro's own sessions, paid API calls) is one token table, and besides the random actions above a model looks at two things in it: its biggest
consumer and the largest cause of what ran with no message of yours. The table also sums what ran with no message of yours, by cause (the watcher, timers, letters, ended helpers, automatic
compacts, launches from scripts, scheduled runs, helpers a rule starts), and that part gets more attention, since you do not see it. Each automatic compact of an idle session whose new chat had
nothing to answer and spent 100 thousand units or more before any message is a finding of its own, with what the handoff and the start cost and how long it waited for a message.
Why: owner, 2026-12-13: «абсолютно все, що витрачає токени» is reviewed; the four kinds and the sample by counts are
his picks.

## Acceptance criteria
- An idle session's automatic compact whose new chat had no message to answer and spent 100 thousand units or more before any gives one finding with its cost; one started by a message, or one you asked for, gives none.
- A session of a project with a lead ends: its problems reach that project's own rule set folder; one of another folder does not.
- A cause seen in one session waits; seen in a second session, a fix that the approver and the replay pass lands and shows in the Lead's retro list.
- A cause seen once and not again in 2 weeks closes by itself and shows in the Lead's retro list.
- No retro step asks you anything.
- A code bug found in a session is handed to the project as a defect and gets no rule fix.
- A cause in your global rules is handled only in ClaudeDevKit, not fixed twice.
- A fix that did not stop the same problem is reverted, tried once more by other means, then parked.
- Your «поверни» about a listed change of the retro reverts it at the next retro run; about a rule a session changed, that session or any other takes it back at once.
- A session spends over 2% of the weekly limit in a day: `spend-kit critical` lists it.
- You answer a session with a calm «ні, не так»: the next day it is a record with its cause.
- A conversation with 20 of your messages, 2 high and 1 medium: score 6; the lowest of its kind is read whole.
- Five rounds of the same question between two sessions: the next retro run has them as a record.
- A Lead sends an order that says it will ask you about the same point, and replaces it after your answer: the next
  retro run has it as a record. A Lead that held a step back until your answer and then allowed it: no record.
- A helper is sent back with a fact its order lacked: the next retro run has it as a record. A helper sent back for a
  plain bug in its code: no record of the talk.
- 55 talks with helpers were sent back in the week: 40 of them and 20 random others are read, and the closing message says 15
  were left out.
- A weekly reading ends: its closing message to the Lead names each kind of automatic work with its count and cost, and a random action of each kind
  was read.
- 150 new messages the day after a retro, all calm: no retro is due; a week after the last weekly reading one is.
- A cause is seen in a second session a day after the last retro: the fixing run starts 3 days after that retro, not sooner.
- One find, seen once, waits: the run comes 7 days after the last one. No find and no new message for a month: no run.
- Your messages show one cause in two sessions of one day: the Lead gets it the same day.
- The daily read breaks half way: the messages it did not read are read the next day.
- A project's daily read uses no retro session and about 0.05 million units; the store of records counts them as the retro's spend.
- A session sends another a bare «ок»: the send is refused.
- A week with one fix that changes what you see: the Lead offers the report once, naming the change count and effect; a
  week with only wording tweaks: no offer.
- A week whose only change came from your own remark: no offer; one a session made by itself: the offer.
- A session edits a rule and names the problem it answers: after 10 later sessions with no return a script closes it as worked; a return
  puts it before the reviewer. An edit with no named problem is one of the 10 drawn in the week, or closed unchecked.
- A rule edited in a session right after your correction: the next weekly reading reads that part whole.
- The retro's second fix of its own files in one week, on its own finding: refused.
- A retro run ends: its last message is its report to the Lead, never a question in its own chat.
- The docs cleanup finds a rule written in two homes: the next retro run fixes it, with no second sighting.
- Two rule files repeat one rule, one with a detail more: a retro run that searches one of them leaves one home with
  that detail and a link in the other file; no later run lists that fix for a check, while it still lists an ordinary one.
- Two weekly readings in a row, with rule files left that no run has searched: the second searches others.

## Built in
- `plugins/rules-kit/scripts/retro.py`
- `plugins/rules-kit/scripts/subscriptions.py`
- `plugins/rules-kit/scripts/parts.py`
- `plugins/rules-kit/scripts/talk.py`
- `plugins/rules-kit/scripts/packets.py`
- `plugins/rules-kit/scripts/fixes.py`
- `plugins/rules-kit/scripts/retro_items.py`
- `plugins/rules-kit/scripts/retro_daily.py`
- `plugins/rules-kit/scripts/retro_due.py`
- `plugins/rules-kit/scripts/retro_checks.py`
- `plugins/rules-kit/scripts/claude_ask.py`
- `plugins/rules-kit/templates/cause-matcher.md`
- `plugins/rules-kit/scripts/retro_messages.py`
- `plugins/rules-kit/scripts/retro_talk.py`
- `plugins/rules-kit/scripts/retro_spend.py`
- `plugins/rules-kit/scripts/retro_samples.py`
- `plugins/rules-kit/scripts/retro_analyse.py`
- `plugins/rules-kit/scripts/report_page.py`
- `plugins/rules-kit/scripts/record_signs.py`
- `plugins/rules-kit/agents/part-reader.md`
- `plugins/rules-kit/agents/message-reader.md`
- `plugins/rules-kit/agents/talk-reader.md`
- `plugins/dev-kit/hooks/message-form.py`
- `plugins/rules-kit/agents/approver.md`
- `plugins/rules-kit/agents/replayer.md`
- `plugins/rules-kit/templates/global-rules-subscription.md`
- `plugins/rules-kit/bin/rules-kit`
- `plugins/rules-kit/hooks/retro-start.py`
- `plugins/rules-kit/hooks/retro-end.py`
- `plugins/rules-kit/hooks/hooks.json`
- `plugins/rules-kit/skills/retro/SKILL.md`
- `plugins/rules-kit/agents/rule-reviewer.md`
- `plugins/dev-kit/skills/project-lead/SKILL.md`
- `plugins/pc-kit/rules/hub.md`
- `plugins/pc-kit/hooks/hub-rules.py`
- `tools/tests/test_retro.py`
- `tools/tests/test_fixes.py`
- `tools/tests/test_hub_rules.py`
- `tools/tests/test_subscriptions.py`
- `tools/tests/test_parts.py`
- `tools/tests/test_retro_messages.py`
- `tools/tests/test_retro_daily.py`
- `tools/tests/test_retro_samples.py`
- `tools/tests/test_message_form.py`