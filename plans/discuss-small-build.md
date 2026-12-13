# Discuss: a «Discuss:» session builds small agreed work itself

Owner's words (2026-12-13, L: ClaudeDevKit): «А скажи мені, дискашн сесія після того, як завершила роботу, тобто я схвалив якісь там зміни, то чи вона може почати сама виконувати роботу, якщо там робота невелика, чи вона обов'язково має передати роботу іншій сесії? Це я веду до того, щоб не плодити купу сесій, якщо роботи небагато.» Then: «Запусти обговорення, щас вирішимо, як це краще.»

Today: after the owner's «так» to the short plan the «Discuss:» session sends ЗАКРИТО, its last line is «Обговорення закрите, будову запускає Lead.», and the Lead starts a Manager (plugins/dev-kit/skills/project-lead/discuss.md). On 2026-12-13 the build of «Discuss: Ретро і прибирання документів» was handed to an already running Manager instead, on the owner's ask.

The Lead's draft idea, shown to the owner: «Записати: сесія «Discuss:» після твого «так» сама робить невелику правку, без нової сесії? Рекомендую: так - менше нових сесій, коли роботи на одну-дві правки.» Not agreed yet: this talk decides.

Points to settle: what counts as small; who merges and closes; the talk session's model and cost against a Manager's; the rule that all rule changes are retro items (owner, 2026-12-13); handing small work to a running Manager as another way.

## Talk notes

- Direction confirmed (owner, 2026-12-13): after his «так» a «Discuss:» session may build a small scope of work itself, not only one or two edits. Owner's words: «сесія ... цілком може виконати якусь невеликий скоп роботи без шкоди для якості, і тим більше це зекономить токени». Bound: it builds itself only while that costs no more tokens than a new session doing the same work. His worry: the talk's context holds disagreements and dropped ideas that may cloud the build.
- Checked fact (plugins/dev-kit/claude-facts.md:790): a warm cache read costs about 1/20 of a cold rewrite; right after the owner's «так» the talk's cache is warm.
- Accepted (owner, 2026-12-13): the build runs from the written «Owner's approval» section only, never from the talk; the session hands the doing to helpers whose brief is that section. Owner: «Якщо ж буде робота виконуватися по якомусь самарайзу, який в будь-якому випадку створює дискашн-сесія для того, щоб передати, то ок.» Checked: a `dev-kit:coder` helper starts with only its brief, so the talk's dropped ideas never reach it.
- Owner, 2026-12-13: «Я тобі надав купу ідей, тепер ти сам маєш вирішити, як краще це зробити.» The points below were decided by this session under that mandate.

## Owner's approval

Goal: a «Discuss:» session builds a small agreed scope itself, so no new session is started for little work, with no loss of quality and no more tokens than a new session would spend.

1. **Who decides and when.** The «Discuss:» session decides who builds when it writes the short plan. One plan point says it in plain words: «Будую сама, через помічників» or «Будує нова сесія, її запускає Lead». The owner's «так» to the plan covers that choice. No separate question.
2. **What counts as small** (all must hold): no new or changed screen (a screen keeps today's path: «Approved design», a Manager, a review session); the work fits in at most two `dev-kit:coder` briefs, each with named files and a success criterion; no paid API call; no hard-to-undo step (deleting data, an outside publish, a change on another machine); the work lies in this repository. Anything else goes the old way.
3. **Build from the written section only.** The helpers' briefs are cut from the «Owner's approval» section, never from the talk's memory, so dropped ideas and disagreements never reach the builder. The talk session writes no code itself beyond a fix of a few lines the review asks for; it judges and checks.
4. **Order after the owner's «так».** In the same turn it sends the Lead a `ДО ВІДОМА` «Будую сама за планом, `ЗАКРИТО` після будови», so the Lead shows it as working and starts no Manager; then it builds in its own worktree: coder helpers apply the briefs; the session runs the checks a Manager runs before hand-in (`dev-kit:test-change`, a `dev-kit:reviewer` over the diff, `dev-kit:documentation` for the docs the change touches; a rule-text change goes through `rules-kit:edit-rules`); it commits, pulls main, resolves conflicts and pushes its branch as the project's git rules say. Then, only if no owner message came after the «так», it sends `ЗАКРИТО` with a line that the work is built and is on its branch.
5. **Merge and close.** The Lead merges and closes it as today ("Acceptance and merge", "Before the merge of a «Discuss:» session"), with the steps of "Acceptance and merge" (plugins/dev-kit/skills/project-lead/SKILL.md) it runs on a Manager's branch, plus the «так» check of "Before the merge of a «Discuss:» session". The Lead starts no Manager for that talk. A session that cannot go on sends `ЗАСТРЯГ`, as a Manager does.
6. **Last line to the owner.** When the session builds itself, its last line is «Обговорення закрите, будую сама, вливає Lead.» shown right after the «так», before the build starts; nothing more is written to the owner, so an owner answer is never lost. If the owner writes after it, the session stops its helpers, keeps what is built on its branch, answers, and the talk reopens as today: the change goes into the written section, the plan is shown again, and after the new «так» the build goes on from the branch, redoing only what the change touched. Nothing merges without `ЗАКРИТО`.
7. **A build that grows.** If during the build the work stops being small (a third brief is needed, a check fails twice), the session stops, commits nothing it is unsure of, and sends `ЗАКРИТО` saying the build is handed to the Lead with what is done; the Lead starts a Manager from the written section as today. A point that turns out undecided is asked of the owner in the same chat; the talk reopens as in point 6.
8. **Model and cost.** No new setting: the talk already runs on Opus with medium reasoning, the same as a Manager; `dev-kit:coder` runs on its own model. Right after the «так» the talk's cache is warm, and the builder helpers start clean, so the talk's long context is read only for the short check turns.
9. **Rule changes.** A rule edit built this way is an ordinary rule change: it becomes a retro item tracked for whether it helped, as already agreed (plans/discuss-retro-docs.md point 1). Nothing special here.
10. **A running Manager.** When the work belongs to a Manager already running in the same area, the Lead may still hand it there, as on 2026-12-13; the talk session marks it in the plan point instead of building («Віддаю в «M: <назва>»»).

Where to write: plugins/dev-kit/skills/project-lead/discuss.md (the first prompt, "Short plan" with its last line, the line «Then the Lead starts a Manager» in the end rule, "Before the merge of a «Discuss:» session"), plugins/dev-kit/messages.md (`ЗАКРИТО`: built or handed; `ДО ВІДОМА` and `ЗАСТРЯГ`: a «Discuss:» session that builds as a sender), plugins/dev-kit/skills/project-lead/SKILL.md "Acceptance and merge" (a built «Discuss:» branch is merged like a Manager's), and docs/features/hand-work-to-the-project-lead.md section "A discussion ends in the feature file" as an accepted rule with the owner's words.

## Build

Built points 1-10 (dev-kit 0.1.248): discuss.md new section "A «Discuss:» session builds small work itself", messages.md rows, project-lead SKILL.md triage and merge lines, manager SKILL.md, feature doc. Rule reviewer findings fixed (one left: plugin-backlog.md ДО ВІДОМА letters are scoped to other projects, so no change).

Spend: ~1% of the weekly limit, estimate; API: 0 USD
