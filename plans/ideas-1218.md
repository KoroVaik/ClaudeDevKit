# Six plugin ideas of 2026-12-18

Source: the last six entries of [IDEAS.md](../IDEAS.md), from «A session changes its kind in place» to the end (the owner's
words, places and cheapest tests are there).

Agreed by the owner («Так» / «Ок», 2026-12-18; build, no question to him about the idea itself):
1. «A «Design:» session sends a shot with every look change».
2. «A new question is shown together with the ones still open».
3. «A «Design:» fix of one screen's remark fixes its cause on every screen».
4. «agent-kit: I cannot only for a checked technical limit».
5. «agent-kit: a request for the owner to act goes as plain text, never through the interactive question tool».

Not agreed yet, only a check and a proposal, no build:
6. «A session changes its kind in place on the owner's word»: run its cheapest test, then write here the shortest way that
   works (a change in place, or a fresh session from a handoff) with its weak spots, for the Lead's question to the owner.

Watch for:
- Item 2 changes the agent-kit rule that an open question is never repeated; find every restatement of that rule and
  its hooks, and the Lead's own question window, which keeps its form.
- Item 5: the Lead's form hook does not know «Зроби:»; the owner's `agent-kit.json` is outside this repository.
- Another session talks over `plugins/dev-kit/scripts/title_count.py` at the same time (c/talk-title-unknown): it counts
  «Зроби:» and question blocks, so tell the Lead when items 2 or 5 need a change there; do not edit that file.

Success criterion: items 1-5 are in the rules with their hooks and tests, each entry leaves IDEAS.md, every touched
plugin is bumped once with its release mark, lint and tests are green; item 6 has its test result and a proposal here.

## Item 6: the test and the proposal

Test, 2026-12-18 (Claude Code, a background bypassPermissions session whose own folder is the worktree `ideas-1218`; two
throwaway worktrees, removed after): in another worktree under `.claude/worktrees/` and in one beside the repository (as
the Zhratva sandbox lies) `git status`, a commit and a file written with the Write tool all passed; in the second one also
a shell edit. The host did not refuse. Not tested: a session that entered its worktree with `EnterWorktree` (a refusal for
git outside it is on record, `plugins/dev-kit/claude-facts.md`, "The host's worktree guard blocks writes ..."), and a
rename of a running session.

Live case, Zhratva, the same day: «Discuss: Виправлення перед пілотом» became «Design: Виправлення перед пілотом» as a
fresh session in the sandbox folder, loading a handoff and keeping the branch and the running sandbox.

Proposal: a fresh session from a handoff, not a change in place. On the owner's word the session saves a handoff
(`continue-work-in-another-context save`) and asks its Lead; the Lead starts the new kind in the folder that kind needs
(the sandbox for «Design:») with `load <file>`, registers it with `--predecessor` and closes the old one after «picked up».
Only rule text in `discuss.md` and `design.md`; no new command.
- Weak spots: the talk's details outside the handoff are lost; the owner must open another chat (its link goes in the old
  one); it costs a session start; the Lead is still needed once per change.
- A change in place keeps the context, but: the shell goes back to the old folder after every call, so each command must
  name the sandbox path; a resume or `/clear` starts in the old folder; the kind is read from the name in the registry, the
  local name and the app title, so it needs a new rename command; the old worktree must stay until the end.

Question for the owner: «Змінювати тип сесії через нову сесію, яка підхоплює розмову?» (раджу так, бо це вже спрацювало
у Zhratva без нового коду).

## State

Items 1-5 are built. `title_count.py` needs no change: it already counts numbered questions of a block and, with no block,
a «Зроби:» line; "-" already reads as an answer.
For the Lead, outside this repository: `labels.buttons` in the owner's `agent-kit.json` and the two mentions of the buttons
in the owner's global `CLAUDE.md` ("Reply language") have no user left.
Spend: ~0.5% of the weekly limit, estimate; API: 0 USD
