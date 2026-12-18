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
