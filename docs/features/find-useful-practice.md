# Find useful practice

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
People share how they work with Claude and how they solve problems like the owner's, on hundreds of blogs, channels and in papers. The owner cannot
read them. A project that turns this search on looks through them by itself and, rarely, brings him one checked idea worth building; he answers
yes or no.

## Rules
### Only what would really help
A find brings the project a new approach, another architecture, a measured gain or a ready tool for a problem it really has. News, new models and advice everyone
repeats are not finds. Before he hears of it, the article is opened whole and checked against the project: does it already have this, was it decided against, does the problem exist, is
the evidence real. Nothing found means no push.
Why: owner, 2026-12-31: «реально щось, що користь може принести, вплинути».

### How often
ClaudeDevKit looks through its sources every week, Zhratva and the Unity game once a month. Zhratva and the game also search the web once a month
for an answer to one open question of their own, in articles of any year; each project keeps at most 5 such questions, and its Lead fills them by itself.
Why: owner «Так», 2026-12-31. In the trial a month of titles gave nothing for the two narrow projects, and a search by Zhratva's own question gave its one find.

### One short push, and the question in the Lead's chat
A push comes at most once in 7 days from a project, never between 23:00 and 08:00; a second find waits its turn, the better one first. It says what was found and what it would
change here, and ends with «що думаєш?», with no link: «ClaudeDevKit: Claude вміє сам шукати застарілі й суперечливі правила для агентів. Можна перевірити наші, що думаєш?» A tap opens the chat of that project's Lead,
where the question waits. Finds on how the agents work come too. One find is never pushed twice.
Why: owner, 2026-12-31: rare pushes, «мабуть, навіть не треба ніяких лінків»; how rare is tuned by what he says to them («Там уже будемо тестувати»).

### His «ні» is remembered
On «так» the Lead takes the idea as a new request of his. On «ні» it is kept with his reason, and the same idea does not come again, also when another author tells it. «Потім» or no answer is
no «ні»: the question stays open.
Why: owner «Так», 2026-12-31.

### A wide collection of sources, read cheaply
One shared collection (751 sources on 2026-12-31: blogs, Telegram channels, YouTube, GitHub, Hacker News, arXiv) serves every project; each project takes its topics and may add its own sources. A script gathers new titles
daily with no model; a cheap model reads all of them, and at most 15 articles a term are opened. A title judged once for a project is not judged
again, a repost included. A source that does not answer for 14 days, has no post for 90 days, or gave a project 200 titles and none worth opening rests for 60 days and is then tried again.
Each source names its language, so all sources of a language can go out in one step; those in Russian are in.
Why: owner, 2026-12-31: «по тайтлам можна напхати туди цілу купу статей, тому ми нічого не втрачаємо». The Russian ones: the session's reading of his «все, що тільки можна», told to him with no objection.

### Time sets the rhythm, not the number of articles
A reading starts when the project's term has come. The owner first spoke of a threshold («якщо там більше, ніж якийсь поріг, то запускається сесія»); his later yes to the fixed terms replaced it, and he was not told so in so many words. A count that
starts a reading earlier is added if he asks.

### One standard for every project
A project turns the search on with a section of its profile and a schedule line, with no change of the plugin. A new source goes in only after one check: a script can read it, its newest post is under 60 days
old, and at least 2 of its 20 newest titles fit. One that failed is written down as tried, so no later hunt takes it up again.
Why: owner, 2026-12-31: «щоб це було стандартизовано, щоб він знав, як шукати, що можна додати».

### It never costs work its limit
From 90% of the weekly limit (95% in its last day) no model call of the search starts; it goes on after the reset. The owner's full stop and both saving modes hold all of it.
Three failed tries in a row are told to the project's Lead.

### No session is started
The whole search is a script: the round of the sources, the title calls and the check. The check is one Claude call that can only read files of the project and the fetched articles, so a
stranger's page can make it do nothing. Only a find that may be pushed wakes the Lead.

Known limits: a Telegram token is not used (it gives the whole account), so private channels and groups are not read; whole articles are not kept, only the checked finds with the
verdict; an article behind a sign-in or a page that refuses a script counts as not read and never passes.

## Acceptance criteria
- A title judged once for a project is not judged again, a repost included ("A wide collection").
- A reading with no picks starts no check, and a check with no find makes no push ("Only what would really help").
- A find brings one push; a tap on it opens that project's Lead with the question; a second find in the same week waits ("One short push").
- After «ні» the same idea from another source brings no push ("His «ні» is remembered").
- A new project turns the search on with its profile section, its schedule line and, if it wants, a questions file and a hunt, with no change of the plugin ("One standard").
- With the full stop on, or near the weekly limit, no model call runs ("It never costs work its limit").

## Built in
- `plugins/rules-kit/scripts/practice.py`, `plugins/rules-kit/scripts/practice_sources.py`, `plugins/rules-kit/practice-sources.tsv`
- `plugins/rules-kit/templates/practice-*.md` (the prompts and the brief of a hunt), `plugins/rules-kit/skills/useful-practice` (what a session does)
- The profile section: [Project profile](../tech/project-profile.md); the hourly run: [Schedule wakes for project sessions](scheduled-wakes.md)
