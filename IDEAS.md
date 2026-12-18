# Ideas

Raw ideas for the plugins (`dev-kit`, `web-kit`, `unity-kit`, `pc-kit`) that the owner has not agreed yet, and plugin
change requests from agents in other projects: they add their wanted plugin changes here instead of editing the
plugins; the plugin's own agent decides and builds them after the owner's yes. A project's own web-kit or unity-kit
change needs no entry: that project's session lands it (`dev-kit:manager`, "Exception: a project's own kit plugin").
An idea leaves this file when the owner agrees it (it becomes a task in [BACKLOG.md](BACKLOG.md), a feature rule or a
plan) or drops it.

Entry format: see the Idea kind in [the documentation standard](plugins/dev-kit/skills/documentation/SKILL.md).
A reviewed entry gets a `Verdict:` line (the project lead's recommendation) and waits for the owner's yes or no.

## PC Service: own remote client for agents

What: a status page that refreshes itself (the built `plugins/pc-kit/scripts/status-page.py` page is a snapshot), built by a script from a status file per project that also keeps a history of finished tasks; then maybe an own Claude client app with grouping by project, what waits on me and health.
Why: the phone app's session list lacks grouping by project and what waits on the owner (`plugins/dev-kit/claude-facts.md`, "The phone app's session list does not group by project or show what waits on the owner"); the attached snapshot goes stale.
Cheapest test: serve the page from the PC (or publish it) and open it from the phone once; the own client waits on that answer.
Verdict (2026-11-20): keep as an idea; owner: yes. Both the live page and its task history wait on one open point: where a live page lives and how the phone opens it; the own client app is parked behind it.

## A manager (C) with its own sub-sessions

What: a task session gets more freedom inside its feature and starts its own sub-sessions (a sub-C under a C for a huge dependent part), taking over part of the lead's duties. Not supported today: dependent parts stay in one C with parallel subagents, an independent part goes to P as a new task.
Why: owner, 2026-11-15 (lead authority discussion): managers should take over part of the lead's duties with sub-managers; left unsupported for now, to revisit if a subagent's context proves too small.
Cheapest test: give a C a dependent part too big for one subagent's context and see whether the talk between C and sub-C stays away from P.
Verdict (2026-11-20): keep as an idea: `manager/SKILL.md` still bans a C's own sessions and no case since 2026-11-15 showed a subagent's context too small. Owner: yes.

## Retro: decision items reused across projects

What: every retro decision (a "no, the rule is not to blame" too) becomes a local file with a short cause key; another project's retro reads only the list of keys and opens the matching decisions; one that worked in two projects becomes a dev-kit rule and its file is deleted. Needs a way to keep the number of decision files manageable over time.
Why: owner, 2026-11-21: reuse of experience between projects; today each project's retro starts from its own items only.
Cheapest test: replay one real case, e.g. a decision of the Zhratva retro, and see whether the ClaudeDevKit retro would have found it by its cause key.
Verdict (2026-11-22): keep as an idea; moved from the finished retro plan, the owner has not agreed it; no case yet shows it missing. Owner: yes (2026-11-23).

## Retro reviews every kind of talk, not only talks with the owner

What: after the whole-conversation review of the owner's talks (plans/retro-talk.md), the same scoring and improvement search for the talk between sessions, between a session and its helpers, and for how a Lead starts other sessions (where a new session was not needed, and so on); the owner's own talks stay first.
Why: owner, 2026-12-07 («Discuss: Ретро розбирає розмови з тобою»): «треба буде оформити розгляд проблем при спілкуванні між сесіями, при спілкуванні сесій з помічниками, тобто для всіх видів спілкування. Звісно, що найпріоритетніше це те, як сесії спілкуються зі мною. І також треба, як сесія лід ... створює інші сесії, де це надлишкове ... Поки що це додаємо в беклог». Today the sends batch of `rules-kit messages` already marks needless messages between sessions one by one.
Cheapest test: one past Lead day scored by the agreed criteria; a redundant session start is found.
Verdict (2026-12-09): keep as an idea - the owner said «Поки що це додаємо в беклог». Owner: yes (2026-12-09, via the Lead).
## A project's own session kind picks its push level

What: a project's profile names its own session kind and which push level it follows (quiet talk, critical talk, or a
work session the Lead pushes for); dev-kit runs the pushes the same way.
Why: today only the «Discuss:»/«Interaction:» title prefix (and the Lead's critical mark) picks the self-push; a project with its own session kind
could not set its pushes. From «Discuss: Коли слати пуші», [Push fewer times](docs/features/fewer-pushes.md).
Cheapest test: wait until a project adds its own session kind, then map it in its profile by hand.
Owner said (2026-12-11): «Поки відкладаємо як ідею, просто не обов'язково до імплементації. Хай воно буде.»
Verdict (2026-12-13): keep as an idea; owner: yes (2026-12-11).

## web-kit: screenshot specs of real app screens are kept in the project and reused

What: `plugins/web-kit` rules `browser-checks.md` (~line 115, "the caller writes the spec") first look for a saved spec in a project-profile folder for shot specs, run or extend it, and save a new screen's spec there; only the PNGs go to the screenshot folder. `agents/shot-taker.md` (~line 50, spec written into the output folder) writes or updates the spec in the folder the brief or profile names and reports whether the spec is new or changed. The profile names the folder (Zhratva already does: `.claude/dev-kit.md`, `tools/shots/`). Open points: a saved spec signs in with a `"@<path>"` password path and hard-codes ports, both differ per worktree - check whether `web-kit-shot` accepts a relative path or a placeholder; selectors in a saved spec go stale, so the rule says "update", not "trust".
Why: Zhratva, 2026-12-16: the owner asked for screenshots of three admin cards; shot-taker wrote the spec from scratch into the session's temp folder (about 10 minutes, ~57 tool calls), and the spec would be lost with the session. Owner: «Чому так по тупому організовано. Тобто купа роботи тупо зникне». He approved this entry on 2026-12-16 («Так»).
Cheapest test: the next screenshot request of the same screen in Zhratva reuses `tools/shots/admin-review-cards.json` and finishes in a few calls.
Verdict (2026-12-16): do, but in Zhratva: it enables web-kit, so its own session lands this web-kit change (`dev-kit:manager`, "Exception: a project's own kit plugin"); the Lead hands it to L: Zhratva with the open points (`web-kit-shot` resolves a relative password path from the working folder and has no port placeholder). Owner: yes (2026-12-16).

## discovery-round: the session's own view also covers an idea about how a mechanism works

What: `plugins/dev-kit/skills/discovery-round/SKILL.md` (step 4, ~lines 112-117, "Every idea of the owner ... gets the session's own view") is worded only for screens and wording ("as an ordinary user of the screen would judge it"). Extend it to an owner's idea about how a mechanism works (a script, a flow, a restart): the session first reads how it really works now in the code and scripts, then replies with the weak spots found there and its own better design; never with the idea repeated as a list and a question to record it.
Why: Zhratva, 2026-12-16 («Discuss: Перезапуски застосунку»): the session repeated the owner's restart-script idea as bullets and asked to record it; owner: «Не біси мене своєю наївністю, що я все правильно сказав. Я дав тобі ідею, а ти давай думай, як зробити це правильно і краще.» The real design (build before swap, keeper notices stale code, worker separate) came only after. Owner approved this entry on 2026-12-16.
Cheapest test: in a Discuss talk, give an idea for a mechanism and see whether the first reply names a checked weak spot and a better variant.
Verdict: done in dev-kit 0.1.270.

## agent-kit: the mistake-form hook asks for only the missing lines, not a resend of the reply

What: `plugins/agent-kit/hooks/mistake-form.py` (message at line ~32, "Write the reply again: the first line ...") and the agent-kit rule "Process mistakes" (`plugins/agent-kit/rules.md`) say that on the hook's demand the agent sends only what is missing (the «**Помилка:**» line and the cause, and the rule-edit question if missing), never a repeat of the rest of the reply. The hook text is reworded to ask for exactly that.
Why: owner, 2026-12-16, Job project, session «Discuss: Технічна співбесіда Google»: the hook said "Write the reply again", the agent re-sent the whole reply and the owner got the same text twice («Нащо ти наспамив мені з тексту одно і то ж?»). His yes to the fix: «Давай все прав.»
Cheapest test: replay the case: a reply that admits a mistake without the mistake line; the follow-up message holds only the missing lines.
Verdict: done in agent-kit 0.2.21.

## dev-kit-sessions check: no `missed` line for a Manager that is done and waits on a review

What: the Watcher keeps sending `missed: <Manager> | no report for N min of work` to the Lead every ~11 min for a Manager whose task is built and sent as ГОТОВО, but whose merge waits on a «Discuss:» session's acceptance. Its state is `done` in `claude agents --json`. A ВКАЗІВКА asking it to send ЧЕКАЮ did not stop the lines. Idea: `dev-kit-sessions check` does not count work time after the Manager's ГОТОВО (or while its job state is `done`), or treats a Manager waiting on a review as `ЧЕКАЮ`.
Why: Zhratva, 2026-12-17, «M: Вибір і вкладка Смаки»: 7 `missed` lines from 33 to 94 min. Each line wakes the Lead for nothing; the `missed` rule is for a Manager still working.
Cheapest test: a registry entry with a ГОТОВО sent and state `done`; `check` emits no `missed` line.
Verdict: done 2026-12-17 (dev-kit 0.1.275): the report clock no longer counts an idle Manager whose last letter is ГОТОВО as working, even with a background run of its own left open.

## web-kit design-screen: in a picture show the question comes first and «Рекомендую» stands under it

What: `plugins/web-kit/skills/design-screen/SKILL.md`, "Show to the owner", bullet "The text" (~line 143: "it is one recommendation line ... and one question"): word it so the question comes first and the «Рекомендую» line stands under it, in the same questions block form as every other question (agent-kit "Questions to the user").
Why: Zhratva, «Discuss: Вигляд сповіщень», 2026-12-17: a session put «Рекомендую» above the question in a picture show; owner: «Чому ти рекомендацію дав ... перед питанням?». He approved this entry («Так»).
Cheapest test: the next picture show in any session puts «Рекомендую» under the numbered question.
Verdict: done in web-kit 0.4.28 (design-screen, "Show to the owner": the question first, «(раджу так, бо ...)» under it).

## web-kit design-screen: a board that still fails after two designer rounds is shown as a drawn fix, never as words only

What: `plugins/web-kit/skills/design-screen/SKILL.md`, "The loop before each show", step 4 (~line 92): a board or variant the designer still fails after the second iteration is not shown, and the owner gets its open defects in words and one question. Change it: the session draws the fix of the remaining defects (a fresh designer run passes it) and shows that picture with its question; a look question never goes to the owner in words only. The caption says what changed, not that the designer rejected the earlier look.
Why: owner, Zhratva «Discuss: Вигляд сповіщень», 2026-12-17: a session followed step 4 and asked a look question with no picture; owner: «Звідки я знаю? Я не знаю, як це виглядає.» He approved this entry («Так»). He also said the designer's rejection itself is not needed once the fix is drawn.
Cheapest test: the next board that fails two designer rounds reaches the owner as a drawn fix with a picture, never as a text list of defects.
Verdict: done in web-kit 0.4.28 (design-screen, step 4 of the loop).

## web-kit designer: review how its work is organized, not only its checklist

What: review how the web-kit designer's work is organized, not only its checklist: today each session writes its own narrow brief, and the designer checks mostly what the brief asks; it also states sizes from a shot it cannot measure (it said a card was 125 px when it was 72 css px at scale 1.75). Ideas to weigh: a fixed full pass the brief cannot narrow (look, space, rank, samples), measured sizes from the shot tool instead of eye estimates, and a pass/fail form that names each check done.
Why: owner, Zhratva, 2026-12-17 («Discuss: Сповіщення над списком страв»): «Він надто часто тупить... підхід, можливо, в нього невірний. Підхід до його організації роботи.» In that talk the designer passed a notice card twice the height of its text, because the brief asked only about the text.
Cheapest test: rerun the designer on the Zhratva shot `C:/Users/korov/.claude/jobs/2476533a/tmp/lt/nt-lt-f.png` with a narrow brief and check whether it now flags the empty space (rule 2c, `plugins/web-kit/agents/designer.md:95-100`).
Verdict: done in web-kit 0.4.28 in part: every check runs whatever the brief narrows, no eye-guessed pixel sizes, a `Checks:` line in the report. Measured sizes from the shot tool are not built: `web-kit-shot` prints no element sizes yet; a separate entry if wanted.

## web-kit designer: an icon button does not need a text label

What: `web-kit:designer` demands a text label on icon-only buttons. In Zhratva (2026-12-17) it failed a round icon button on a sandbox tool panel and cited the gallery entry `hint-icon-says-nothing`, which is about an icon used as a hint ("tap to choose"), not about a button. Owner: "icon is quite enough"; he does not want the designer pushing text onto icon buttons. Fix: in the designer agent (and the gallery README note for `hint-icon-says-nothing`) limit "say it in words" to hints and to icons whose meaning is not common; an icon button with a common or clearly chosen icon needs only an accessible name, never a visible text label, unless the owner asks.
Why: the over-applied rule makes boards heavier and keeps reopening a settled look; the approved gallery entry `list-removed-by-cross-icon` already shows an icon button is fine.
Cheapest test: rerun the designer on Zhratva's board `docs/mockups/mobile/src/design-tweak-panel.json` (round 🛠 button) and check it no longer asks for a text label.
Verdict: done in web-kit 0.4.28 (designer.md after check 4; gallery note on `hint-icon-says-nothing`).

## agent-kit: sessions delete files with a form Claude Code does not flag, never `rm` with a glob or a variable path

What: sessions must not delete files with `rm` plus a glob or a variable path (for example `cd <dir> && ... rm -f shots/*`); they use a way Claude Code does not flag (for example `find <absolute dir> -maxdepth 1 -name '*.png' -delete`, or Python with an absolute path). Where: agent-kit's rules (`docs/windows-tools.md`, or a short line in the shell section), maybe also a PreToolUse hook that nudges on such an `rm`.
Why: Claude Code never auto-approves a recognized dangerous `rm`, even in bypassPermissions (`plugins/dev-kit/claude-facts.md`, "An rm with a variable path asks for permission even in bypassPermissions"). On 2026-12-17 the Zhratva Manager «M: Сповіщення над списком страв» (transcript 35e41996) ran `sed -i ... && cd <job tmp> && python ... ; rm -f shots/*; web-kit-shot ...` and the owner got a permission prompt on his phone mid-work and had to approve it. Owner: yes (2026-12-17, in L: Zhratva).
Cheapest test: a background bypassPermissions session runs the recommended delete form on a glob of files in its job tmp folder and gets no prompt.
Verdict: done in agent-kit 0.2.25 (2026-12-18): the test passed (find -delete on a glob in the job tmp ran with no prompt); the variable-rm hook now refuses a glob delete too; line in docs/windows-tools.md.

## A session changes its kind in place on the owner's word

What: a session can change its kind in place (for example «Discuss:» to «Design:») on the owner's word, instead of the Lead starting another session; today `design.md` and `discuss.md` have no rule for the change. Proposed shape (the Zhratva Lead's thinking, not decided): (1) the session asks its Lead once (one «Design:» per project, the sandbox must be free), then follows the other kind's section from that moment; its context stays. (2) Working copy: commit the talk's notes, merge its branch into the new branch made by `sandbox-start` in the fixed sandbox copy, retire the old worktree at the end. Open risk: the host may refuse git or edits outside the session's own worktree (`plugins/dev-kit/claude-facts.md`, "The host's worktree guard blocks writes to the main checkout from another worktree"); then the fallback is a fresh session of the new kind from a handoff file and the old one closed. (3) Name: a `dev-kit-sessions rename` that changes the registry name, the local name and the app title together (title by PUT, `claude-facts.md`, "The app's session title is set once, at the first Remote Control connect"), since the self-push, the waits and the Lead's rules read the kind from the name prefix. (4) The same path back («Design:» to «Discuss:») and for «Interaction:». (5) The Lead picks «Design:» at the start when the owner's ask is fixing front-end things live in a project that has a sandbox.
Why: Zhratva, 2026-12-18, the owner in «Discuss: Виправлення перед пілотом»: «Давай попросим ліда, щоб подумав як додати можливість перекваліфікувать сесію в іншу. Тобто цю сесію було б правельно переробить в Design. І тут все фіксить в сендбоксі а не передавать це ліду щоб він плодив сесії». A talk about small fixes had to hand each fix to the Lead, who started a Manager per fix. Evidence to add later: the Zhratva session is trying the in-place change by hand today; its Lead will report whether the host allowed the sandbox copy.
Cheapest test: in a throwaway background session started in one worktree, run `git status`, a commit and an edit in another linked worktree and see whether the host refuses.

## A «Design:» session sends a shot with every look change

- What: in dev-kit's `design.md`, "How a «Design:» session works": after each step that changes a screen's look, one headless shot of that screen goes with the one-line report and the sandbox link; today the live page stands in place of a picture.
- Why: Zhratva, 2026-12-18: the session described the new «Запис» screen in words with only the link; the owner asked «Чому скоін не надаєш?» and said «Так» to this rule.
- Cheapest test: in the next «Design:» session each look step carries its shot with no ask from the owner.

## A new question is shown together with the ones still open

- What: in agent-kit's «Questions to the user»: when a new question comes while another is unanswered, the message lists every open question, numbered, and ends with the joint line («Приймаєш мої поради до обох?»); today the joint line is required only when both are in one reply, and an open question is never repeated.
- Why: Zhratva, 2026-12-18: a rule question and a look question went in two messages with no joint line; the owner asked «Тут уже 2 питання?» and «Чому не спитав чи приймаю я поради до обох?», and said «Так» to this rule.
- Cheapest test: with one question open, a second one arrives: the reply shows both and one «Так» closes both.

## A «Design:» fix of one screen's remark fixes its cause on every screen

- What: in dev-kit's `design.md` («Design:» sessions): when the owner's remark about one screen has a cause that applies to other screens, fix the cause everywhere at once, and name in the reply the places where it is still missing. Example of the result: «**Готово:** кнопка відгуку є на всіх екранах, крім входу.»
- Why: Zhratva, 2026-12-18, the owner in the talk «Discuss: Виправлення перед пілотом»: the feedback button was added only on the list he named («Тут нема кнопки для додавання відгуку»), then he hit the same gap on the next screen («Тут нема кнопки. Чому така проблема всюди мати цю кнопку?»); he approved recording this rule on 2026-12-18.
- Cheapest test: replay that remark on a past «Design:» session part with the new line and see whether the first fix covers every screen.

## agent-kit: "I cannot" only for a checked technical limit; a step left to the user says where, on which device, what

- What: in `plugins/agent-kit/rules.md`, section "Verify before you claim", after the line about «{{labels.unchecked}}» (~line 26), add: `- Say "I cannot" only for a checked technical limit; otherwise say "not allowed" (name the rule) or "not tried". A step this leaves to the user is told as where, on which device, and what they do there.` The exact wording still needs the rule review (`rules-kit:edit-rules`).
- Why: Job project, 2026-12-18, «Discuss: Паролі на сайтах роботодавців»: a session told the owner «не можу» where an extension's ban was the reason, and «кілька дотиків на телефоні» without saying what he opens; he thought it simply did not want to do it. He answered «2 так» to this rule.
- Cheapest test: replay that talk part with the new line: the reply says "not allowed" and names the ban, and the phone step names the app, the screen and the taps.

## agent-kit: a request for the owner to act goes as plain text, never through the interactive question tool

- What: in agent-kit, a request for the owner to act goes as plain text («**Зроби:** ...» plus `Чекаю на підтвердження "+"`), never through the interactive question tool; "-" or other words mean it did not work. Places: `plugins/agent-kit/rules.md:219-222` (the rule), `:223-226` (the notification-test clause becomes redundant), `:388-390` (scheduled runs, shorten); `plugins/agent-kit/values.json:31` and the owner's `agent-kit.json` `labels.buttons` (no user left); `plugins/spend-kit/skills/spend/SKILL.md:40-43` (the Console sign-in request); `plugins/dev-kit/skills/project-lead/interaction.md:20-21` (two names for one form). Checked first: `plugins/dev-kit/hooks/lead-reply-form.py` does not list «Зроби:» as a block title, a result line or a one-liner, so on an event turn a Lead reply that opens with it or holds it outside a block is a miss (a «**Зроби:** ...» line inside a listed block passes as a bold-label line); the hook needs «Зроби:» added where the form allows it, or the entry's places need a Lead exception.
- Why: Zhratva, 2026-12-18, «Discuss: Виправлення перед пілотом»: asked to tune sliders through the window, the owner said «Нащо ти кидаєш діалогтве вікно? Не тре а так робить, воно заважає», and «Ок» to this rule. No recorded reason for the window was found.
- Cheapest test: replay that request with the new line and see that no question tool call appears.
