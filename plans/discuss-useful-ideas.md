# Talk: a regular search for useful practice

Task of «Discuss: Пошук корисних ідей». Entry: [IDEAS.md](../IDEAS.md), «Regular search for useful practice». Feature file: `docs/features/find-useful-practice.md` (to be written when the talk settles what he gets;
the name may change).

## The owner's words

2026-12-27, in the notebook of MyLife, verbatim:
«Запиши ідею для проєкту Cloud Dev Kit. Що? Було б круто. Зараз там є вже збір інформації по оновленням Клода, які там фікси, фічі викатують, це непогано. І кидаються пуші на мій телефон, що ось таку-то зміну внесли і відповідно оновився наш проєкт, відповідно до цього це є. Але хотілося б, щоб проводився якийсь аналіз якихось сайтів чи ресурсів, де люди діляться своїми напрацюваннями по роботі з Клодом, АІшками в цілому. А також, тобто, що можна заімплементити в нашому цьому проєкті Cloud Dev Kit, щоб спростити, покращити роботу, можливо, ідеї якісь можна знайти корисні, там, покращити функціональність в чомусь, тобто якусь інсайдерську інформацію по цьому. І так само, з таким же принципом, щоб Cloud Dev Kit, по суті, це постачає механізми для розробки інших проєктів. Відповідно, розробити такий механізм, щоб інші проєкти змогли підключити регулярний ресерч інформації по їхньому домену. Тобто, наприклад, той же проєкт Жратва буде шукати, за яким алгоритмом там можна заімплементити підбір смаків юзера. І, тобто, мені будуть іноді приходити от такі пуш-повідомлення, що ось є така інтересна штука. Зайди, подивись. Я натискаю і відкривається чи там лід-сесія, чи якась, просто пуш-повідомлення приходить, і я знаю, що можна от таку інтересну штуку заімплементити. Є така ідея. І можна її обговорити.»

2026-12-31, to the Lead's question whether to open this talk: «Давай.» That is a yes to the talk only; nothing of the idea is agreed yet.

## What exists already

- [Claude updates news](../docs/features/claude-updates-news.md): a daily script reads official Claude sources, Claude reads only what changed; pushes, quiet hours, the weekly rumours. Its parts may carry this idea.
- [Similar plugins](../docs/findings/similar-plugins.md): one search by hand, 2026-11-07.
- The current goal is the same quality for less of the weekly limit ([the product overview](../docs/product.md)): the cost of a regular search counts.

## Points to settle

- What a find must be to be worth his time, and how it reaches him: a push that opens a session, a push alone, or a digest.
- Which sources and how often, for these plugins and for another project's domain; what a project writes to turn it on.
- What the session checks itself before it shows a find, so he gets few and good ones.
- A trial by hand first (one search for the plugins, one for Zhratva's taste question), with the finds shown to him, may settle more than questions do.

## Talk so far

2026-12-31, the owner confirmed the reading («Ну да») and said how he sees it:
- Cheap: with known sources a plain script counts new articles; only past some threshold a session starts, on a cheap model.
- A find must really bring something: a new approach, another architecture, a real gain («реально щось, що користь може принести, вплинути»).
- Before a push the find is checked against the project, at least basically: code, architecture, docs.
- The push is short: what was found, that it might be built, «що ти думаєш». No link to the article («мабуть, навіть не треба ніяких лінків»).
- Rare pushes; how rare is tuned by trying («Там уже будемо тестувати»).
- Open, in his words the hardest: «я не знаю просто, де брати джерела».

Checked 2026-12-31 (one plain fetch each): readable by script: Hacker News search, simonwillison.net, latent.space, dev.to, GitHub search, arXiv, eugeneyan.com. Reddit refused all three (404, 429).

### Trial by hand, 2026-12-31

- Plugins: titles of about a month from Hacker News, two blogs, dev.to and popular GitHub plugins; 7 pages opened; no find worth a push. Closest: context-mode (keeps tool output out of the context), but its figure is
  its author's own and counts bytes, not the bill or the quality.
- Zhratva: subscription does not work there: the food recommendation query on arXiv gave 0 new papers in 90 days, 2 in a year. One find came from a web search by the project's own question, in a paper of 2016.
- The find: the tournament's 36 picks change the weight only of the dishes that played (Zhratva `backend/Zhratva.Core/Mobile/LunchTournament.cs:139-145`); Yum-me (arXiv 1605.07722) spreads each pick to
  similar dishes (60 people, acceptance of recommendations +42.63%; about 15 picks, that figure from a summary, not verified). It measures likeness by photos with a trained model; likeness by components, which Zhratva already counts for
  first-round pairs, is our own adaptation, not proven. Not in Zhratva's IDEAS.md or BACKLOG.md; the photo version would meet the reason the vector taste model was set aside.
- What follows for the design (the session's view, not agreed): two ways to look. New articles from feeds, for a domain where much is written (the plugins); a rare search by the project's own open questions, of any
  year, for a narrow domain (Zhratva). So nobody has to supply a list of sites. A count threshold alone would hold back one good article in a quiet week: the count needs a longest wait beside it.

### Telegram, 2026-12-31

- He said «окей, окей» to writing the find into Zhratva's ideas (handed to a helper), and asked for Telegram channels as a source: «зачасту в телеграм-каналах багато корисної інформації поститься»; a bot, or his token.
- Checked by plain requests: the public web page `t.me/s/<channel>` gives the last 10-20 posts with dates and text, older ones by `?before=<id>`, with no bot, sign-in or key (4 public channels of 4 read). Private channels have no such page.
  A channel's owner can switch the page off (said by scraper vendors, not checked).
- The session's view: no token. A user's Telegram session gives the whole account, private chats included (general knowledge, not checked in Telegram's docs). A bot reads a channel only where it is an admin (secondhand).
- Waiting: which channels he reads.
- He showed «KAGANOVSKY: все про AI» and its group «KAGANOVSKY AI: Chat», and asked to read the channel without joining. The address is `kgnvsk_ai` (found by search, his screenshot's post of 30 December is there):
  its posts were read by script from the public page, no sign-in. The group's address is not found; groups are not read this way (general knowledge).
- He asked for research channels too: «Не обов'язково тільки АІ, а щось по алгоритмам, [...] те, що вірогідно може десь бути корисне». Probed 23 by script, 2026-12-31. Alive and on topic: `RecSysChannel` (reviews of recommender papers, fits Zhratva),
  `inforetriever` (recommenders, fewer posts), `gonzo_ML` (reviews of ML papers), `llm_under_hood` (cases of building with LLMs, fits the plugins), `hacker_news_feed` (top of Hacker News). All but the last are in Russian, two of the
  four by people of Yandex: he has not said if that suits him. No live Ukrainian or English channel of reviews found in two searches. Noise or dead: `eboutdatascience`, `algorithmica` (trading), `DeepLearning_ai`, `bytebytego` (ends 2023),
  `ai_machinelearning_big_data` (adverts).
- He asked if up to 1000 articles can go into one session at once. The session's view: titles and first lines of 1000, yes; full texts, no: a funnel (all titles, then the few best opened whole, then a check against the project).

### The big hunt for sources, asked by him 2026-12-31

- His words: «Запусти тоді саба, або декілька сабів [...] нехай вони, як саранча, облазять все, що тільки можна. І шукають, на що можна [...] взяти до уваги, додати в наш збірник, де це можна автоматично робити». «по тайтлам можна напхати туди
  цілу купу статей, тому ми нічого не втрачаємо, назбиравши цілу купу джерел».
- They also think how to organise it: «нехай подумають теж, як краще це все організувати. І буде в нас своя база знань, своє нове джерело новин».
- For any project, one standard: «Є ще проєкт по Unity, і він також там буде шукати джерела, щоб це було стандартизовано, щоб він знав, як шукати, що можна додати».
- The question on Russian-language channels: he wrote «все, що тільки можна»; they are gathered with the language noted, so they can be taken out in one step.
- Settled by his words: a wide collection, titles read in bulk, only the few best opened whole.

### What the hunt brought, 2026-12-31

- The collection: the shared source file (now `plugins/rules-kit/practice-sources.tsv`), 751 sources that a script read that day: agents 222, algorithms 211, Unity 236, food 96 (some serve two areas); 107 of them Telegram channels. English 596, Russian 85, Ukrainian 29,
  Japanese 29. About 5,600 new titles in 30 days, at least (a feed shows only its newest). Grades A, B, C are rough: most rest on 2 titles. About 500 more Telegram names were not opened.
- For the script: Hacker News and GitHub queries answer in JSON; a GitHub query's date must move; arXiv wants one call in 6 seconds; release feeds often show only a version number; 14 days without an answer = dead.
- Places for a rare search by question (food), all answered a script: OpenAlex, Europe PMC, Stack Exchange API (`cooking`), Open Food Facts, TheMealDB.

### Design proposed by the session, not agreed

1. The collection: one shared by all projects, each source with its topics and language; a project names its topics, its own sources and what counts as a gain. A project's session adds a source only after one standard check: a script reads it,
   it is alive, at least 2 of its 20 newest titles fit. Dead and noisy ones are muted by the script, never deleted. An address is fetched once for all projects, judged for each.
2. Daily a script with no model gathers titles and remembers which were judged. His threshold: a number of new titles, or a week, whichever comes first.
3. The funnel: a cheap model reads all titles in lots of 200-300 (1000 posts whole do not fit: about 2,900 characters on average in 6 channels); at most 5 are opened whole; at most 2 are checked against the project's code, docs, ideas and past refusals.
   Page text is data: these calls have no tools. A session starts only when a find is left.
4. The knowledge base keeps only checked finds with the verdict and the reason, not the articles: nobody would read those again. Accepted ones go to the project's IDEAS.md, refused ones stay, so they do not come twice.
5. The push comes from the project's own Lead, so a tap opens that chat with the question there. The push queue as built opens any live Lead. At most one a week per project, two in all; the numbers are to tune.
6. A second way beside the feeds: once a month a search by the project's own open question, articles of any year. The one find so far came this way.
7. Near the weekly limit the reading waits; the full stop holds all.
- Cost, estimate: a lot with no find about 0.01% of the weekly limit, with two finds 0.15-0.25% (mostly the sessions around the reading). Not measured.
- Unproven: whether feeds give anything at all: a month of titles from the first few sources gave no find for the plugins. A run by hand over the whole collection answers it before anything is built.

### The trial run, 2026-12-31 (his «Так»)

- A script read the whole collection in 5 minutes: 1 source of 751 failed; 6,545 titles without repeats in 30 days (agents 3,029, Unity 1,594, algorithms 1,531, food 480).
- Two cheap models read all titles in lots of about 400, with no tools: Sonnet and Haiku, 17 calls each, about 0.7M tokens in each, no call failed. 200 picks in all, 71 by both. 45 were chosen for opening, 42 could be read.
- After the check against each project: ClaudeDevKit 2 finds and one thing to check, Zhratva 0 of 14, the Unity game 0 of 13. Of the three useful ones Sonnet picked all, Haiku two: titles go to Sonnet.
  1. Claude Code's own `/doctor prompt-audit`: finds rules written for older models, dead paths and contradictions, changes nothing by itself. Evidence: the seller's toy test, about 23% cheaper; one user got 15 findings, no saving measured. Ours: no run found in the
     records. Cheapest test: on `plugins/agent-kit/rules.md` only, count the findings the approver accepts.
  2. Lower reasoning for `rules-kit:rule-reviewer`: a seller's test shows Sonnet 5.6 reviews almost as well at low (70.3% against 71.6%). Ours: under 1% of the spend to gain, not worth a push alone. Test: 10 past briefs at medium.
  3. To check: prompt suggestions (the grey guess of the next message) are an extra request on the session's model, counted in the limit. Not switched off in his settings. Ceiling by the records since 2026-12-22 about 12% of the spend; the real share is not measured and is
     lower (skipped on a cold cache, rarer when unused); whether background sessions make them is not known. Fix: `"promptSuggestionEnabled": false`; the loss is the grey hint. His settings: his yes.
- A side find for Zhratva: the last pick of a tournament deletes the saved picks (`LunchTournament.cs:125-137`), so the test in its new idea must rebuild the pairs from the ranking (28 of 36). To pass on.
- What it says of the design: feeds pay for ClaudeDevKit. For a narrow project a month of feeds gave nothing, the search by its own question gave one find: there the question search goes first, the feeds are read rarely. The project check is what keeps pushes rare: of 45
  good-looking titles 3 were left.
- 2026-12-31, «Так» to switching the grey hints off: `"promptSuggestionEnabled": false` is in his `C:/Users/korov/.claude/settings.json`. The effect on the limit is not measured.

## Owner's approval

2026-12-31, «Так» to «Регулярний пошук: проба дала дві корисні знахідки, а план із п'яти пунктів стоїть вище. Будувати його так?». The five points, as he saw them:
1. ClaudeDevKit looks through its sources every week, Zhratva and the Unity game once a month.
2. Zhratva and the game also search once a month for an answer to an open question of their own.
3. A push comes at most once a week from a project, and none when nothing is found.
4. A tap on the push opens the chat of that project's Lead, where the question waits whether to do it.
5. His «ні» is remembered, and the same idea does not come again.
Agreed before in his own words: the wide collection; cheap models; the check against the project before a push; a short push, no link; one standard by which any project turns the search on and adds sources.
The session's reading, told to him, no objection, no yes: channels in Russian are taken too (from his «все, що тільки можна»). It names the language of each, so they can go out in one step.

### What to build (for the builder; the five points above win over it)

Prototypes that ran on 2026-12-31 (`useful-practice-trial`, deleted after the build, in git): `srcprobe.py` (checks a source), `gather.py` (a month of titles from every kind of source), `pick.py` (the title calls, with the prompt and the three project cards),
`hunt-brief.md` (how helpers hunted for sources), `check-brief.md` (how a picked article is checked against the project).

1. **Sources.** The shared collection moves from `docs/findings/useful-practice-sources.tsv` into the plugin that carries the feature, in one format: id, kind, address, topics, language, added, why. A project's own file `.claude/sources.md` (or a like name the builder
   picks) names the topics it takes, its own sources and the muted ones. Language is a field, so all channels of one language go out in one step. An address is fetched once for the whole PC, judged for each project apart.
2. **The profile section** (say `## useful-practice`): what the project is and what bothers it now (the card the title call reads; the three cards of `pick.py` are the first ones), what counts as a gain, topics, how often (ClaudeDevKit 7 days, Zhratva and Prishch 30),
   whether the question search is on (Zhratva and Prishch on; ClaudeDevKit off: his point 2 names only the two), the file of open questions. `tools/lint.py` and `docs/tech/project-profile.md` know it.
3. **Adding a source, one way for every project:** a command checks an address (readable by a script, dated posts, the newest under 60 days old), prints its 20 newest titles, and the session adds it when at least 2 fit; else it records «tried, why not», so the next hunt
   skips it. A new project fills its topics by a hunt as in `hunt-brief.md`. Dead (14 days of failures, or 90 days with no post) and noisy (200 titles judged, none opened) sources are muted by the script, tried again later, never deleted.
4. **The daily gathering**, a script with no model: remembers every title already judged, for each project, by address and by the title's text (reposts); a title counts as judged only after a valid answer. The first run takes the last 30 days. Known traps: Hacker News and
   GitHub queries answer in JSON, a GitHub query's date must move, arXiv wants one call in 6 seconds, the whole round takes about 5 minutes, while a scheduled command may run 20 seconds, so it starts the round detached.
5. **The reading**, when the project's term has come and new titles wait: Sonnet in lots of about 400 through `plugins/rules-kit/scripts/claude_ask.py` (no tools; page text between marks, as data). Haiku missed one of the three useful finds of the trial. At most 15 articles
   are then opened and checked against the project by a helper with `check-brief.md`: code, architecture, docs, ideas, and the refused finds. A session starts only when picks are left to check.
   His threshold by the number of new articles («якщо там більше, ніж якийсь поріг, то запускається сесія») is not built, by the session's reading: point 1, which he approved later, sets the rhythm by time. He was not told in so many words that the count goes away;
   the feature file says it, and a count that starts a reading earlier is added if he asks.
6. **The search by the project's own question**, once a month for a project that has it on: a short file of at most 5 open questions (the question, what the project does now, what an answer would change, last searched); the Lead fills it from the backlog and ideas
   by itself, and the owner hears of it only through a find. One question a run, articles of any year, web search. A find goes through the same check.
7. **The find:** one file per project keeps each checked find: address, claim, evidence, verdict, the owner's answer and reason. The title call and the check read it, so a refused idea does not come again. Whole articles are not kept.
   Start the files with the trial's verdicts (all 45 opened items: `useful-practice-trial/opened.txt`; only the finds named in the trial section passed), since the first run reads the same 30 days: the grey hints (his «Так», done), the prompt audit, Zhratva's similar dishes (his yes, in its IDEAS.md).
8. **The push:** every find that passed the check brings one, also a find on how the agents work: that is what he asked for («що можна заімплементити в нашому цьому проєкті Cloud Dev Kit, щоб спростити, покращити роботу»). Only a mere wording of a rule goes to the
   approver instead, as always. The way, with no new message kind: the check session writes the find into the project's finds file; the scheduled command of that project prints it when a push is allowed (no push of a find in the last 7 days, not 23:00-08:00, the better find
   first), which wakes that project's Lead; the Lead pushes and puts the question in its queue, so a tap opens the right chat. To change for it: the named exceptions and the text form in `plugins/dev-kit/skills/project-lead/pushes.md`, the wake line's handling in the
   Lead's skill, and the question check there, which would drop a find's question as «внутрішнє» (`SKILL.md`, the queue's reader check): a find's question is exempt.
   Text: what was found, what it would change here, «що думаєш?», no link; the address stands in the finds file in case he asks. Samples he saw on 2026-12-31: «ClaudeDevKit: Claude вміє сам шукати застарілі й суперечливі правила для агентів. Можна перевірити наші, що думаєш?»
   His «так»: the Lead takes it as a new request of his. «Ні»: into the finds file with his reason. «Потім» or silence is no «ні»: the question stays in the queue as any other, with no second push for the same find.
   **Who starts what:** the same scheduled command starts the shared daily round (one for the PC: a lock and the day's mark, whichever project comes first) and prints «due» when picks wait to be checked; the woken Lead starts the check session, as it starts a retro run
   (`rules-kit start` is the model: name, registration, closing, the list of starters that lint checks). To test first: that the detached round outlives the scheduled command.
9. **Limits:** the script itself holds the model steps from 90% of the weekly limit (95% in its last day, as the retro's hold in `plugins/dev-kit/skills/project-lead/limits.md`; the store's `limits` view, `week_pct`), since that file only tells Leads what to do; the check
   session is named there too. The full stop and both saving modes hold all: `autostart.stopped()` before every model call. `claude_ask.ask` checks neither and defaults to haiku and 90 s: pass the model and a wait of about 400 s.
10. **Turn it on** for ClaudeDevKit, Zhratva and Prishch (their profiles are edited as those projects' rules say). Agreed only for these three.
11. **Docs:** the feature file `docs/features/find-useful-practice.md` (epic «Work through a project lead»), the IDEAS.md entry goes away when built, the map, the profile standard.

Where the code lives (the news script's plugin `rules-kit`, `dev-kit`, or a new plugin) is the builder's choice; so are the numbers in points 3-5, to be tuned by what he says to the pushes («Там уже будемо тестувати»).
Dropped, with the reason: a Telegram token (gives the whole account; public pages are enough); Telegram groups (no public page); a library of all read articles (nobody reads it); a session per find (a costly session he may never open).

**Acceptance:** a title judged once is not judged again; a reading with no picks starts no session, a check with no find makes no push; a find brings one push, a tap on it opens that project's Lead with the question; after his «ні» the same idea from another source brings none; a second find in the
same week waits; a new project turns the search on by its profile section, a hunt with the add command and, if it wants the question search, its questions file, with no change of the plugin; with the full stop on nothing runs.

**Finds of the trial to hand on:** the prompt audit on our rules (item 1 of the trial's finds; read-only, its results go through the approver), the reasoning of `rules-kit:rule-reviewer` (item 2), the note for Zhratva's idea.

## Built, 2026-12-31 (branch `c/useful-practice`)

- Points 1-9 and 11 are built: [the feature](../docs/features/find-useful-practice.md). ClaudeDevKit is switched on by its profile.
- Point 10 is done: Zhratva and Prishch are switched on in their local main (not pushed, as their push rules say), with 5 and 3 open questions. Two of Prishch's questions were refused twice by the approver (one is answered on
  its physics branch, one described the hair wrongly) and dropped; its Lead adds others.
- Their first runs, 2026-12-31, by hand: 0 fails in both; each searched one question, opened 15 articles, 0 passed, so no find waits and no push goes out. Of 507 and then 740 sources 27 and then 63 did not answer, YouTube addresses among
  them; the cause is not checked (ClaudeDevKit's round at night had none), and the script tries them again.
- Differs from the plan: no check session. The script itself makes the check, one call that can only read files; so the Lead is woken only by a find, and nothing has to be started, registered or closed.
  Reading outside the project's folder was refused to it in a trial. The finds are kept outside the repositories (`~/.claude/rules-kit/practice/`), so the script never dirties a checkout.
- The first real run, 2026-12-31: 425 sources in 2 minutes, none failed; about 4,400 titles in 11 calls, 15 articles opened, 1 passed (find 19: a test on 42 tasks shows a detailed process for agents costs more for the same quality). It waits for the merge:
  the first hourly run in the daytime after it wakes the Lead with it. The verdicts of the trial are in the finds files, so its 45 articles do not come again.
- The wake of the Lead worked live on 2026-12-31 at 08:27 with find 19 (the Lead's word). Not checked live: a wake of L: Zhratva or L: Prishch, since no find has passed there.

Spend: ~1.6% of the weekly limit, estimate (the talk, the hunt and the trial 0.8%, the build 0.5%, the two projects 0.3%, their first runs not counted); API: 0 USD.
