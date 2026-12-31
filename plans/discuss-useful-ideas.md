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

- The collection: [useful-practice-sources.tsv](../docs/findings/useful-practice-sources.tsv), 751 sources that a script read that day: agents 222, algorithms 211, Unity 236, food 96 (some serve two areas); 107 of them Telegram channels. English 596, Russian 85, Ukrainian 29,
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
