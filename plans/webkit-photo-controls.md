# web-kit: photo controls in mockups (left uncommitted by Zhratva)

L: Zhratva, 2026-12-14 00:11 (ДО ВІДОМА): the talk «Discuss: Відгуки 2026-12-13-2» (Zhratva) left uncommitted web-kit
changes in the main checkout of ClaudeDevKit: build-mockups.mjs, default-mockups.css, spec-format.md (a photo block gets
`blur`, `close` and `over` buttons; the buttons block code moves into `buttonsHtml`). The owner agreed that plan in
Zhratva. The diff is in plans/webkit-photo-controls.patch (taken from the main checkout).

Do: apply the patch, check it builds a mockup that uses blur/close/over and one that does not (no change in output for
old specs), bump web-kit's version and releases.json as `.claude/dev-kit.md` says, delete the .patch file, commit.
Success: the old specs render as before; the new fields render; lint and web-kit tests pass.

Spend: ~1% of the weekly limit, estimate; API: 0 USD

Done: Zhratva specs rebuilt with old and new script; only the spec using blur/close/over changed; web-kit 0.4.19.
