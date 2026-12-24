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
Owner said (2026-12-24, asked whether he still misses such a page): «Ні, відкладаєм на по ім» (put off).

## A project's own session kind picks its push level

What: a project's profile names its own session kind and which push level it follows (quiet talk, critical talk, or a work session the Lead pushes for); dev-kit runs the pushes the same way.
Why: today only the «Discuss:»/«Interaction:» title prefix (and the Lead's critical mark) picks the self-push; a project with its own session kind could not set its pushes. From «Discuss: Коли слати пуші», [Push fewer times](docs/features/fewer-pushes.md).
Cheapest test: wait until a project adds its own session kind, then map it in its profile by hand.
Verdict (2026-12-13): keep as an idea; owner: yes (2026-12-11: «Поки відкладаємо як ідею, просто не обов'язково до імплементації. Хай воно буде.»).

## Spend expiring API credit evenly up to its expiry date

What: (home: spend-kit) before any session recommends paying for work from the weekly limit or from the API, compare the bonus credit left with an even linear spend up to its expiry date (full sum x days left / days of the term): more left, recommend the API; less, the weekly limit. `spend-kit-api balance` could print the even-spend sum and the side to recommend, so no session computes it by hand.
Why: on 2026-12-24 Zhratva's Lead recommended the weekly limit for a recipe analysis while about 98 of 100 USD would expire on 2027-01-02. The owner approved the rule for all projects («Так.», 2026-12-24): «чим ближче до дати згоряння, тим менше доступних доларів бонусних має бути на рахунку. Якщо їх більше, то має пропонуватися використання API коштів, а не лімітів. І навпаки». Zhratva has it in its recipe-analysis skill, step 2, "Choosing the executor"; once spend-kit has it, that text can become a pointer.
Cheapest test: with the credit log line of 2026-12-23 (98.41 USD left, expires 2027-01-02), `balance` on 2026-12-24 prints about 33 USD as the even-spend sum and recommends the API.

## After a session move, a question about a later step waits for its step

What: (agent-kit, "Questions to the user"; the global skill `continue-work-in-another-context`, Load steps 2 and 6) after a handoff load or a custom compact, an open question about a later step, whose earlier step is not finished, is not re-asked in the first reply; it waits until its step comes. A question the current step depends on is still re-asked at once.
Why: project Job, session «Scheduled: Вакансії», 2026-12-24: the first reply after a handoff load re-asked «внести п'ять заявок у Joblog після цих двох подач?» while the two applications were still being prepared. Owner: «Нащо ти мене зараз це питаєш, ми ж ще не закінчили подачі. Не забивай чат лишнім текстом.» He approved the idea that day.
Cheapest test: replay that first reply with the new wording (a handoff with an open question about a later step): it is not asked; with a question the current step needs, it is asked at once.

## Look variants go to the owner as one small set of one screen

What: `web-kit:design-screen` (`stage2-sandbox.md` step 5) and `browser-checks.md` ("One set per answer") show a look choice as four pictures of one and the same screen: how it was, the recommended look, two more variants. The other variants and screens stay in the live sandbox popup and are shown on his ask.
Why: Zhratva, 2026-12-24, «Design: phone-buttons»: 12 pictures in one turn («Щось багато ти мені наспамив картинок. Давай по черзі.»), then one look alone («показуй фото, як було, який варіант є, і ще пару варіантів. Бо що я тут маю тобі сказати, я не знаю.»). He agreed to this form the same day.
Cheapest test: the next stage 2 show with three or more variants sends at most four pictures, all of one screen, the first one being today's look.

## agent-kit: a short picture caption, and side lines that shrink as the reply grows
What: in agent-kit's rules ("Answering", the bullet on pictures) a caption is only the subject, the value that differs and a few words of opinion in brackets, `1. Щипок, деталізація 6,6 мм (складка широка й м'яка)`, with no line on why the picture is shown and no separate underlined description. Under a set of pictures stands one `**Висновок:**` of 2-3 short sentences. The side lines (`**Помічник:**`, `**На екрані:**`, `**Готово:**`, `**Працює:**`) get shorter the more text the reply already holds: under a long reply or pictures only a few words, `**Помічник:** готує гру (~7 хв)`, with no type or model ("Launch line", "Message forms", and the hooks that check these lines).
Why: Prishch, 2026-12-24, «Interaction: Розробка додавання точок»: three pictures with explaining captions, then a verdict, a launch line and a screen line. The owner: «мені оцей текст він дуже-дуже мішає. [...] Це все дуже розмиває мій фокус.», «в дужках можна писати, що ти про це думаєш коротенько», «кількість їхніх тексту має прямо залежати від того, скільки в твоїй відповіді вже тексту»; his yes to this rule the same day.
Cheapest test: a set of three pictures to compare plus a helper launch in one reply: each caption is one line, one conclusion below, the helper line at most five words.
