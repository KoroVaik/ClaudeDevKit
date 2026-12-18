# Claude updates news

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
Claude changes every day: new versions of Claude Code, the desktop and phone apps, claude.ai, the cloud sessions,
new models, fixed and newly known defects. Today the Claude facts file learns only from what sessions met in their
work. This feature reads the official news every day, so agents work from current facts, the rules that rely on an
outdated fact get fixed, and the owner hears about the big updates.

## Rules
### Everything about Claude, from official sources
The scope is every Claude update: fixed defects, newly known defects, new features and models, for the desktop app,
the phone app, claude.ai, Claude Code in the console and in the cloud. Sources are official pages only: the Claude
Code changelog, the apps changelog (claude.com/changelog), the API release notes, Anthropic news, the models and
model deprecations pages, the status incidents feed, the Claude Code and platform docs indexes (llms.txt). Known
defects come from the Claude Code GitHub issues through a narrow filter (for example widely upvoted bugs), never the
whole stream: it brings dozens of new issues a day.
Why: owner, 2026-12-17: «всі аспекти, які стосуються кода, там, моделей і фічей, тобто всього».

### Checked daily, Claude reads only what changed
A plain script with no model fetches each source every day and compares it with the saved copy. Claude runs only
when a source changed and reads only the added text, never the whole page.
Why: owner «так», 2026-12-17. Measured that day: about 1,200 new words a day from three daily-changing sources;
a facts-keeper run costs a median 0.013% of the weekly limit, so a daily run is about 0.1% a week.

### One knowledge base: the Claude facts file
News goes into `plugins/dev-kit/claude-facts.md`, which agents already read, through its only writer, the
`dev-kit:facts-keeper` agent. A news item updates the matching entry or adds a new one; one home per fact. Each
git commit that changes the file names the source article or page behind the change.
Why: owner «так», 2026-12-17: agents must not search two places.

### A text copy of each source, overwritten on change
A text copy of each source page is kept in the repository, one file per page, overwritten when the page changes, so
git keeps every past version. A new page (a news post) gets its own file. A facts entry cites the copy, so it
stays readable after the page is rewritten.
Why: owner, 2026-12-17: «можна і копії статей просто міняти, в гіті це буде зберігатися».

### Outdated rules fixed by the retro, not by the owner
When a facts entry changes, the instructions that cite it by its title are found by search and handed to the
ClaudeDevKit retro. The retro decides whether each needs a change and fixes it through its approver and replay. The
owner is asked only when the retro is in real doubt; he never gets a stream of proposals.
Why: owner, 2026-12-17: proposals he would approve without reading are noise; «лід має якось сам зрозуміти, чи
варто це вносити».

### A phone push for big updates only
A big update (a new model, a new feature that changes how the owner or the agents work) gives the owner one short
phone push, outside the Lead's chat; about once a week is expected, with no cap. Small fixes give no push. If the pushes come too
often, they are removed.
Why: owner, 2026-12-17: «нехай шлеться... Якщо їх буде забагато, то приберемо».

## Acceptance criteria
- A new Claude Code version appears in the changelog: within a day its facts reach the Claude facts file, and the
  commit names the changelog.
- A day with no change on any source runs no model.
- A changed facts entry that a skill cites: the next ClaudeDevKit retro reviews that skill, with no owner question
  unless it is in real doubt.
- A new Claude model is announced: the owner gets one phone push about it.
- A source page rewritten: its saved copy is overwritten and the old text is in git history.

## Built in
- `plugins/rules-kit/scripts/claude_news.py`: the daily check of the sources with no model, run by the full
  `rules-kit scan` when ClaudeDevKit is a known project; text copies, each day's changed versions and the added lines in
  the retro's local folder. One waiting news line makes the ClaudeDevKit retro due (at most once in 20 hours);
  `rules-kit news-copies` then commits the versions of each day into `docs/claude-news/`, one commit per day (not in a
  plugin: the Claude Code changelog alone is 1.7 MB). Known defects: open bug issues with
  50 or more reactions, and those labelled `oncall` (taken by Anthropic staff). Tests: `tools/tests/test_claude_news.py`.
- `plugins/rules-kit/skills/retro/SKILL.md` (step 4, the facts keeper): news to the facts keeper, the copies and
  the source in the commit, the title search into retro findings, a `ПУШ` to the Lead for a big update (a
  background session's own push is refused).
- `plugins/dev-kit/agents/facts-keeper.md` and the "How to use" of `plugins/dev-kit/claude-facts.md`: news candidates.
