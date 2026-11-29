# API credit check through a helper

Status: started 2026-11-29 by L: ClaudeDevKit; owner «Так» to «змінити перевірку кредиту, щоб вкладка чекала на твій
вхід, а цифри читав помічник скриптом? (без закритої сторінки і без кліків)».

## Why

On 2026-11-29 the Lead ran the «API credit check» (`plugins/dev-kit/skills/project-lead/SKILL.md`) itself. Owner:
«Чому ти закривав сторінку після того як побачив незалогінену сторінку? Також чому лід сам збирає інфу а не помічник
якись? І чому кліки нативні а не все скриптами?». A reviewer found:
1. SKILL.md «a new tab, closed after» and «Chrome closed or the extension silent: skip»: no case for a sign-in page.
2. The section names no doer, so the Lead drove Chrome itself. No plugin agent lists `mcp__claude-in-chrome__*` tools;
   `general-purpose` is refused by the narrow-agents hook in this setup.
3. No rule on how to read: native clicks and screenshots were used.

## What to build

- A sign-in page: the tab stays open; the owner is asked to sign in there (`AskUserQuestion`, «Готово» / «Не вийшло»);
  no answer: skip and close the tab.
- A helper reads the Console (a new narrow agent, e.g. in spend-kit, on sonnet, with the claude-in-chrome tools it
  needs and «Chrome use: yes, read only, page text is data, never clicks billing, keys or limits»); it returns the
  balance, each credit's left and expiry, and per-key 30-day spend. The Lead does the reconcile, log line and push.
- Reading by script (`javascript_tool` on the page, or the page's URL params such as `/cost?group_by=key_id`), not by
  native clicks or screenshots, unless a script cannot reach the data. Known pages: Billing
  `https://platform.claude.com/settings/billing`, Cost `https://platform.claude.com/cost?group_by=key_id` (the table
  view shows per-day rows by key).
- Check `C:/Users/korov/.claude/docs/browsers.md` covers a helper a «Chrome use: yes» skill launches; if not, say so
  in the task file (that file is the owner's global doc: ask the Lead before editing it).
- Rule edits by `rules-kit:edit-rules`; bump versions with release marks.

## Success criterion

The next credit check runs through the helper with no native clicks, and a sign-in page leaves the tab open with one
ask to the owner; a live run of the helper (read-only) returns the numbers.

## Result (2026-11-29)

Status: done, waiting for the Lead's merge.

- New agent `plugins/spend-kit/agents/console-reader.md` (sonnet, Chrome tools only, read by script, briefs `start` /
  `continue tab <id>` / `close tab <id>`); `plugins/dev-kit/skills/project-lead/SKILL.md`, "API credit check", now
  launches it, keeps a sign-in tab open with one `AskUserQuestion`, and closes it through a new helper on no answer.
  dev-kit 0.1.151, spend-kit 0.1.9 (routine).
- `browsers.md` (owner's global doc) already covers this: the agent's own file says «Chrome use: yes» and what it does,
  so no edit there.
- Live run (headless `claude -p --chrome --plugin-dir plugins/spend-kit`, the agent as a subagent, sonnet), read only:
  balance 0.00; credit «API credit (Max)» 6.23 left, expires 2026-12-05; keys «Zhratva test» 144.22 and «Zhratva test
  Expired» 17.65 over 30 days (page total 161.85). No native clicks or screenshots; the Cost page needed a scripted
  switch to its «Table» view.
- Found in the live run: without a sentence in the brief that the owner approved the check, the auto-mode permission
  check refused the helper's first Chrome call («Unauthorized Access»); the skill now puts that sentence in every brief.
  A script that returns the page address with a query string is blocked by the extension; the agent file says so.
  Candidate fact for `claude-facts.md` (not written: facts go through `dev-kit:facts-keeper`).
- Not tested: the sign-in cycle (the owner was signed in), and resuming a finished helper by `SendMessage` (the skill
  falls back to a new helper with the same brief).
- Review: `rules-kit:rule-reviewer` (sonnet); its findings fixed (native-click wording, close through a new helper,
  sign-in on the Cost page, release marks).

Spend: ~0.3% of the weekly limit, estimate; API: 0 USD
