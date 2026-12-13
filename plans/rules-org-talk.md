# Discuss: Організація правил

Status: discussion started 2026-12-08 by the Lead; owner said «Так» to the short plan 2026-12-08 (5 points: global rules name no plugin; one home plus hints, base never names add-ons; plugin base rules and message templates; install check; one-time sweep). Ready for a Manager.

## Owner's words

2026-12-07 (passed by «Discuss: Тести з тобою поза чатом Lead»): «Отже, потрібно завести новий дискашн про організацію
правил, щоб було все чітко зрозуміло. Я не знаю, щоб одні правила посилались на інші і навпаки, щоб не було все
розкидано, щоб кожне правило несло частинку іншого правила, щоб був хоча б натяк на якусь нетривіальну поведінку.»

2026-12-08: «Так» to the Lead's proposal «Запустити нову сесію «Discuss: Організація правил»? (правила посилатимуться
одне на одне, без розкиду)».

## Lead's note

The Lead's reason for the proposal: one rule today is spread over several files (the owner's global CLAUDE.md and its
docs, plugin skills, `plugins/dev-kit/messages.md`, `claude-facts.md`, project profiles).

## Success criterion

The owner's «так» to a short plan, with every agreed point in «Owner's approval» below, detailed enough for a Manager
to build without him.

## Owner's approval

(written by the discussion session)

- 2026-12-08, owner, to the guess «each rule that relies on behaviour in another file carries a short hint and a link
  there»: «Приблизно так», with a doubt about a separate index file of all links: «це зробить систему негнучкой». So
  no index file; links live in the rules themselves.
- 2026-12-08, owner: «Це не має поламать можливість відклбчать незалежні плагіни ... архфтектука має лишаться
  блокова ... двохстороння залежність ламатиме це». Checked: today dev-kit names rules-kit (9 files), web-kit (3),
  spend-kit and unity-kit (1 each) directly; no rule sets the direction of links between plugins; only some places
  use slots. To «Посилання між плагінами тільки від додаткового до основного, всередині плагіна - в обидва боки?»:
  «Тоді ок». Agreed rule: inside one plugin (or the owner's global rules), links may go both ways; between plugins a
  link goes only from the add-on to the base it depends on (web-kit -> dev-kit, rules-kit -> dev-kit, never back);
  where the base needs an add-on's behaviour, it uses a slot or a neutral hint that names no plugin.
- 2026-12-08, owner asked to analyse his idea «every rule should carry a short summary of its logic» with a
  helper's view. Helper (reviewer) and session agreed: a summary per rule duplicates text (edit-rules bans a second
  copy) and drifts; a header per file never reaches a session that does not open that file (a skill body loads only
  when used). The hint must sit in the file the reader opens, at the step where it matters. Explained to the owner
  with three places (scratch explainer «Як це працюватиме»): (1) a role's file points to another role's file
  (Manager -> Lead, as the «Interaction:» line in manager SKILL.md already does); (2) the global rules point to a hook
  that enforces them (word caps -> word-caps hook); (3) an add-on plugin points to the base, the base names no
  add-on («plugins that extend dev-kit» in place of «web-kit, unity-kit»). A hint is one line: «X is set in
  <file>, section Y»; the rule text is never copied. To «Додаємо в порядок зміни інструкцій крок «кому ще потрібно -
  постав підказку»?»: «Так». Agreed build: rules-kit:edit-rules gets a step: after a rule change, name every other
  session role, skill or program (hook, script) that must act on or knows about this rule; put a one-line hint in
  that reader's file at the step where it matters; between plugins only in the add-on. The rule-reviewer / approver
  checks of a rule edit also look for a missing hint and for a base-to-add-on link.
- 2026-12-08, owner on broken links when a part is disabled. Checked: MyPC (and the showcase repos) run without
  dev-kit, while the owner's global CLAUDE.md names dev-kit in 7 lines (for example `dev-kit:project-lead` message
  formats and the push test), so those pointers lead nowhere there today. Owner: «в глобал правилах не повинно бути
  упоминань плагінів ... Там тіки мєстиль вільного спілкування зі мною ... глобал правило варто по максимуму
  обмежить, бо воно часто щось ламає». Checked: the global file's own first line says it holds how to talk with the
  owner and the few bans that must hold at once. To «Переносимо з загальних правил у плагіни все, що їх згадує?»:
  «Так». Agreed build: the owner's global rules (CLAUDE.md and docs/ in the owner's .claude) name no plugin, skill,
  agent or plugin file; every part that does (project-lead message format exceptions, Lead/Manager roles,
  «Discuss:»/«Interaction:» forms, push test, `dev-kit:manager` kit exception, claude-facts pointer, any other) moves
  into the plugin it is about, and that plugin states itself where it wins over the global caps (the global rules
  already allow a skill that names itself as an exception). Global rules keep: how to talk with the owner, and bans
  that hold in every project (em dash, drive-root search, Fable approval, git, browsers and the like), each without a
  plugin name. The direction rule above then covers them too: global rules are the base, plugins point to them, never
  back. The owner's view «dev-kit має бути підключений до всіх проєктів» was not decided; with no plugin names in
  global rules MyPC works without dev-kit.
- 2026-12-08, to «Заразом виправляємо наявні файли: додаємо підказки, яких бракує, і прибираємо посилання з основного
  плагіна на додаткові?»: «Запускай сабів нехай займаються» (a yes). Agreed build: a one-time sweep of the existing
  rule files (owner's global rules and docs, every plugin's skills, agents, messages.md, claude-facts.md, slots.md,
  project CLAUDE.md files and profiles of this repo): (a) add the missing one-line hints where one role, skill or
  program acts on a rule kept elsewhere (known cases: global word caps -> word-caps / message-form / lead-reply-form
  hooks; global wait estimate -> wait-hint hook; project-lead «Interaction:» -> its model rule; manager -> the
  claude-facts entry on how a Manager starts); (b) remove base-to-add-on links: dev-kit names rules-kit (9 files),
  web-kit (3), spend-kit and unity-kit (1 each) - each becomes a slot or a neutral wording, with the hint moved into
  the add-on; (c) the global-rules move above; (d) duplicated rule text found on the way becomes one home plus
  hints (known: the em dash ban repeated in showcase SKILL.md:32, facts-keeper.md:48, edit-rules SKILL.md:64). Every
  edit goes through rules-kit:edit-rules with its review.
- Settled by the session after the closing check (no owner ask needed):
  - The conditional hint («якщо плагін увімкнено» in global rules) is dropped: global rules name no plugin at all.
    The reading check about MyPC is moot for the same reason.
  - The hooks word-caps, message-form, lead-reply-form and wait-hint ship in dev-kit (plugins/dev-kit/hooks/). So a
    global-rules hint about them names no plugin and no file: «ліміти слів може перевіряти хук», «оцінку очікування
    може підказати хук». It stays true in a project without dev-kit.
  - Approval: the owner's yes covers moving text, adding hints and neutral rewording that keep the behaviour. Any edit
    that changes what a session does goes to the owner through the Lead before it lands. Global-rule edits are
    committed in the owner's .claude git repo as rules-kit:edit-rules says.
  - A project's own CLAUDE.md and profile may name only plugins that project enables.
- 2026-12-08, after the short plan was shown, owner (no «так» to it): «уявимо, що цей плагін я передам комусь ...
  плагін має сам перевірити, що загальні правила нічого йому не ламають. Додамо відразу такий механізм». Trial run
  (rules-kit:rule-reviewer acting as the check on the owner's global rules; findings in the session's scratch
  install-check.md): no hard contradictions (each side already names its exceptions); about 20 global lines name
  plugin things, some by the plugin repo's own path (CLAUDE.md:452, docs/tools.md:17,20,23,
  docs/fable-subagents.md:7,9 -> claude-facts.md), process-mistakes.md:15,18-20 name rules-kit:retro,
  dev-kit:manager and IDEAS.md without a guard; the bigger break is the reverse: the plugins rely on the owner's
  personal global rules («owner's global» on 61 lines, «Питання:» on 15, C:/Users/korov paths on 6; word-caps.py
  hardcodes his caps and forms in Ukrainian; narrow-agents.py:10 allows only his `other-repo-editor`; talk.py:34-49
  files «not ukrainian»; manager SKILL.md:323,359 sends plugin requests to his local IDEAS.md). Agreed build:
  - An install check: a script on every session start checks that every name and path the global rules and the
    plugin cite resolves, and that the anchors the hooks need exist; a model pass (sonnet) runs only on plugin
    install or update and when the global rule files' hash changes, and judges real contradictions. The result is
    a warning to the user; the check never edits the user's rules.
  - Owner: «нехай буде якийсь набір самих базових правил, типу затичка». The plugins carry their own minimal base
    rules (reply forms, question block, word caps, language default) used when the user's global rules set none;
    the owner's global rules only override them. Hooks and scripts read the base set, not hardcoded owner values;
    owner-only paths and his agent name leave plugin code (or come from his overrides).
- 2026-12-08, owner: «стиль спілкування буде задіяний до обмеженой кількості відповідей, бо фактично плагін повинен
  спілкуватись восновном темплейтами, щоб я розкмів про що йдеться приблизно навіть не читаючи тіло повідомлення».
  Checked: the Lead already has message templates (project-lead "Message templates"); a Manager's replies in its
  chat and «Discuss:» talks are free text. To «Плагін сам задає шаблони своїх повідомлень, а твій стиль діє лише у
  вільній розмові?»: «Так». Agreed build: dev-kit defines a template for each kind of message a session sends the
  owner (question block «Питання:», done/result, waiting on the owner, status while work runs, request to act,
  closing), each opening with a fixed, recognisable first line so the owner knows the kind without reading the
  body; these live in the plugin's base rules and apply in every session kind (Lead, Manager, «Discuss:»,
  «Interaction:»). The owner's global style rules govern only free talk between templates.
- Settled by the session after the second closing check:
  - The install check is the owner's own request («Додамо відразу такий механізм і запустимо його»), so it is
    agreed; the builder runs the built check once on the owner's global rules and reports the result to him via the
    Lead (the trial run above was only the design check).
  - Base rules are neutral defaults for any user: reply in the user's language, short replies, the template first
    lines. The owner's own values (his word caps, Ukrainian, «Рекомендую» lines) stay in his global rules as his
    overrides; they are not copied into the plugin.
  - Overrides without plugin names: the plugin's base file says «where the user's global rules set the same thing
    (reply length, question form, language), theirs win»; the global rules state preferences in plain words and
    name no plugin.
  - The exact template first lines change what the owner sees: the builder drafts them and the Lead shows them to
    the owner for a yes before they land.
- Origin, checked in plans/owner-tests-talk.md:21 and :66: one change of the test-session talk touched about a dozen
  files, and a Manager lacked a rule that lived only in the Lead's skill.

## Build (M: rules-org-build)

Spend: ~0% of the weekly limit, estimate; API: 0 USD

Template first lines (base rules, in the user's language), owner «Так» 2026-12-08 via the Lead:

| Kind | First line |
|---|---|
| question | «**Питання:**» (as today) |
| done / result | «**Готово:** <що змінилось>» |
| waiting on the owner | «**Чекаю на тебе:** <що треба>» |
| status while work runs | «**Працює:** <що> (~N хв)» |
| request to act | «👆 <дія, де>» (as today) |
| closing | «**Сесію закрито.**» (as today) |

Order: 1 edit-rules hint step; 2 base rules + templates (after yes); 3 global-rules move; 4 base-to-add-on sweep;
5 install check; 6 one-time duplicate/hint sweep; run the install check on the global rules, report via the Lead.

Result (2026-12-08): built on branch c/rules-org-build. Full test suite OK; lint 0 errors; rule-reviewer findings fixed.
Install check run once on the owner's global rules: one contradiction - overrides.json `language.force = "uk"` (it keeps
the retro's old "not ukrainian" check) vs the global "Reply language" rule that allows English replies to English messages.
Behaviour is as before; to settle: drop `force` (the retro then stops flagging English replies) or keep it.
Left for later (code, not rule text): dev-kit scripts still call rules-kit/spend-kit/pc-kit by name (sessions.py, records/);
add-on to add-on links (rules-kit <-> spend-kit, pc-kit -> web-kit/unity-kit); migrations.md web-kit entry; add-on
pointers inside claude-facts.md entries (facts-keeper's file).

## Leftovers (M: rules-org-leftovers)

Spend: ~3% of the weekly limit, estimate; API: 0 USD

Scope found 2026-12-13: dev-kit code names add-ons in 15 files (live calls: sessions.py runs `rules-kit add`
and `spend-kit units`; records/ reads spend-kit prices, pc-kit logs, rules-kit done.jsonl); rules-kit uses
spend-kit in 7 files (retro.py 48 lines: findings, stats, session spend); spend-kit keeps copies of rules-kit
code (signals.py) and names rules-kit agents (experiments.py); pc-kit names web-kit/unity-kit in 5 files;
claude-facts.md names add-ons in 51 lines. Most are live behaviour, not wording.
Proposed mechanism (asked the Lead): each add-on's slots.md gains a `Command` column; a plugin finds a
command or data folder by slot name (retro, paid-api, a new `watcher` slot), never by plugin name; comments
become neutral; add-on-to-add-on calls go through those slots; kept-equal copies point one way only.
Size: large, ~3 h of work, not ~40 min.
Result (2026-12-13): built on branch c/rules-org-leftovers (spec: plans/rules-org-leftovers-spec.md). Plugins find each
other by slot: add-on slots.md tables carry Command and Data; dev-kit's scripts/slot_plugin.py (copies in rules-kit,
spend-kit, pc-kit, a test keeps them equal) replaces the per-plugin clients; pc-kit fills a new `watcher` slot; spend-kit
reads each plugin's own experiments.json; pc-kit reads user-scope plugins from settings. Names left on purpose: the
old env names in slot_plugin's OLD_ENV, watcher parameters -SpendKitDir/-RulesKitDir, THROWAWAY env lists, release
history. Full suite OK, lint 0 errors, reviewer finding fixed. dev-kit, rules-kit, spend-kit and pc-kit release together.
