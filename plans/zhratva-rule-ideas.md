# Rule ideas from Zhratva, 2026-12-13

Build these IDEAS.md entries of the plugin repo (read each in full in `IDEAS.md`; the owner's words and reasons are there):

1. «An open question is re-asked in full after a session move» (owner approved, «Ок»). Note: the owner's global skill
   `C:/Users/korov/.claude/skills/continue-work-in-another-context/SKILL.md` is outside this repo: edit it in place
   through `rules-kit:edit-rules`, as that skill says for the owner's global folder.
2. «Lead answers an owner complaint or question in words before the template» (owner: «Так», L: Zhratva).
3. «Lead writes no text on the host's «say what you are doing» nudge when nothing changed for the owner» (owner: «Так», L: Zhratva).
4. «A console step for the user: the agent also closes the window the script left open» (owner: «Так», L: Zhratva).
5. «Message kinds for a talk that agrees builds with Managers» (a reviewer's find, no owner word; inside the approved
   criteria: add the missing rows to `plugins/dev-kit/messages.md` for uses that already happen).

Success: each rule lives in one place with no clash (rules-kit:edit-rules review passes), the entries leave IDEAS.md,
versions are bumped and `releases.json` marked as the repo's `.claude/dev-kit.md` says, and each entry's «Cheapest test»
is run where it can be run without the owner (or named as not run).

Spend: ~0.1% of the weekly limit, estimate; API: 0 USD

Done: all five built. Tests: hook accepts «**Відповідь:**» first line and refuses bare text (run). Other cheapest tests need live Lead/owner turns: not run. Unit suite: 2 watcher tests failed under full-suite load, pass alone. Global skill edited in place (C:/Users/korov/.claude is not a git repo, so no commit there).
