# Discuss: collecting news of Claude updates, so the facts stay current

Status: talk started 2026-12-17 by the Lead on the owner ask.

Owner words (2026-12-17, verbatim): «Щапусти діскашен де обговтрим збір інформації по апдейтам клода, щоб завжди мати актуальну інфу»

What exists now (read before the talk): `plugins/dev-kit/claude-facts.md` (facts about how Claude apps behave) and its only writer, the `dev-kit:facts-keeper` agent, which re-checks facts after a week or a Claude Code update; the retro re-checked the facts on 2.1.351 today.

## Decided in the talk

- 2026-12-17, owner «Так» to the guess: collect official news of Claude updates regularly, so rules and facts keep up
  with new abilities.
- 2026-12-17, owner: the scope is everything about Claude - fixed defects, newly known defects, new features and
  models - for the desktop app, the phone app, Claude Code in the console and in the cloud. The news is accumulated
  in a knowledge base that agents read for current facts.
- 2026-12-17, owner «Так»: the news goes into the same Claude facts file agents already read, not a separate base; a
  news item updates the existing entry. Owner: each change in git names the article that caused it.
- 2026-12-17, owner: a text copy of each source page is kept in the project, one file per page, overwritten when the
  page changes; git keeps the old versions, so no pile of files. A new page (a news post) gets its own file.

## Checked facts (2026-12-17)

- Change rate (web-fetch helper): daily changers are the Claude Code CHANGELOG (raw text, ~4 versions a week), the
  apps changelog claude.com/changelog (RSS, ~5 entries a day) and API release notes (platform.claude.com, most
  weekdays). Weekly or rarer: anthropic.com/news, models overview, model deprecations, status feed
  (status.claude.com/history.rss), the two llms.txt indexes. New text about 1,200 words a day. Too noisy to read
  whole: GitHub issues of claude-code (~45 new a day); the CHANGELOG file itself is 1.67 MB, so only added lines go to
  the model.
- Cost (records): a sonnet facts-keeper run, median 0.013% of the weekly limit over 39 runs; a daily run is about
  0.1% a week.
- Rules already cite facts by file and entry title (77 plugin files mention `claude-facts.md`), so the rules that
  rely on a changed entry are found by its title.
- 2026-12-17, owner «1 так»: a daily automatic check of the source pages with no model; Claude runs only when a page
  changed, and reads only the added text.
- Owner, 2026-12-17, on updating dependent rules: no stream of proposals to him, since he would agree without reading;
  the agent decides itself whether a change is worth making and asks only when in real doubt. Fact: the retro already
  fixes rules with no owner ask, through an approver and a replay (`plugins/rules-kit/skills/retro/SKILL.md`, top).
- 2026-12-17, owner «нехай шлеться... давай спробуємо»: a short phone push only for big Claude updates (new model,
  new feature), outside the Lead's chat, about once a week; removed if too many.

## Owner's approval

Agreed with the owner (2026-12-17); the detail is in `docs/features/claude-updates-news.md`:
- Daily script, no model: fetch each official source (list and URLs in "Checked facts" above), compare with the
  saved text copy, overwrite the copy (one file per page, a new news post gets its own file).
- On a change: `dev-kit:facts-keeper` gets only the added text and updates `plugins/dev-kit/claude-facts.md`; the
  commit names the source page. Known defects: GitHub issues of claude-code through a narrow filter only.
- A changed facts entry: search the plugins for instructions citing its title, hand them to the ClaudeDevKit retro,
  which fixes them through approver and replay; the owner is asked only in real doubt.
- A big update (new model, a feature that changes how the owner or agents work): one short phone push to the owner per
  big update, outside the Lead's chat; no weekly cap (expected about once a week). The model run that reads the
  change judges "big" and sends the push; the script never judges.
- Start: the existing once-a-day `rules-kit scan` (`plugins/rules-kit/scripts/retro.py`, line 9) runs the source
  check, no new scheduler; a change becomes an item for the ClaudeDevKit retro, which runs facts-keeper on the added
  text, commits (facts-keeper does not commit; the retro's commit names the source page) and sends the push.
- facts-keeper's description and the facts file's "How to use" grow to cover news: models, API, features, known
  defects, not only app quirks.
- Copies: text (Markdown) of each page in one folder of the repository the builder picks next to the facts file;
  a facts entry from news names its source page and the copy file.
- Known defects: GitHub issues of claude-code only past a vote threshold or confirmed by Anthropic staff, plus defects
  the changelogs name as fixed; never the whole issue stream.
- Outdated instructions: the search for a changed entry's title covers the plugins and the projects the retro already
  serves; the found places become retro items, the retro (the Lead's background helper) decides and fixes them.
- Session's choice (method of the owner's goal above): when a facts entry changes, the instructions that cite it by
  title go to the ClaudeDevKit retro, which decides and fixes them through its approver and replay, and asks the
  owner only in real doubt. No new links between files.

Feature file: write `docs/features/claude-updates-news.md` once the talk settles what the owner gets.

## Build (2026-12-17)

Built on branch `c/claude-updates-news`: `plugins/rules-kit/scripts/claude_news.py` (run by the daily full scan),
`rules-kit news-copies`, copies in `docs/claude-news/` (kept out of the plugins: the changelog is 1.7 MB), the retro's
facts-keeper step takes news, changed titles become retro findings, a big update goes as `ПУШ` to the Lead (a
background retro cannot push itself). Live run against every source worked; tests pass (all 84 files).
Not checked live: a whole retro run on real news (first one comes the day after the merge; day one only stores copies).

Spend: ~0.3% of the weekly limit, estimate; API: 0 USD
