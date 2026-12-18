# Plugin ideas of 2026-12-18

The batch of entries in [IDEAS.md](../IDEAS.md) with no `Verdict:` line.

## Build (owner: yes, 2026-12-18, in each entry)

1. «web-kit designer: judges what a rebuild dropped»: the designer gets the shot from before the change too and gives a
   verdict on each part that vanished (better without it, or bring it back). Its decision, not a fixed "keep it" rule.
2. «design session: a new slider puts away the old ones»: when a place gets its controls, the keys of every control of
   earlier, settled places go to `hidden` in the state file; a hidden control's value keeps working.

## Review only (no yes of the owner yet, do not build)

3. «web-kit designer: sizes measured by the shot tool».
4. «dev-kit discuss: a talk does not settle by itself a point that changes rules or the owner's work».

For 3 and 4: check the entry against the current rules and code, then write its `Verdict:` line in IDEAS.md with the
recommendation and its reason. Report each to the Lead as one plain yes/no question with a reason.

## Success criterion

- The cheapest test named in entry 1 is run and the designer names the removed icon with a verdict.
- The rule of entry 2 stands in `design.md` with one home and no clash; its live test waits for the next «Design:»
  session (an item in BACKLOG.md).
- Entries 1 and 2 are removed from IDEAS.md, versions bumped with a release mark, the repo's checks pass.

## Result (2026-12-18)

- 1 built (web-kit 0.4.32). Test: the real designer on a before and an after shot of a card list with its pictures
  removed, the brief naming only the added pick box: 2 of 2 runs name the pictures and say "bring it back". The old
  designer text, given the same before shot, noticed the loss too (1 run): the main gain is that it now gets that shot.
- 2 built (dev-kit 0.1.297); its live check is in BACKLOG.md. The entry says Zhratva's popup guide already has this rule;
  the guide on Zhratva's main only says the owner hides a control with ⚙, so whether the popup follows a `hidden` the
  session writes is not checked.
- 3 verdict: drop. The designer failed a half-empty card without sizes too (1 run with sizes, 1 without).
- 4 verdict: build, limited to points with no explicit yes of the owner.

Spend: ~0.1% of the weekly limit, estimate (without the 5 test runs of the designer); API: 0 USD.
