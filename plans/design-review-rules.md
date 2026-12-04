# Design review rules after the Zhratva pilot review (2026-12-04)

Status: started 2026-12-04 (M: Правила перегляду дизайну), from L: Zhratva on the owner's ask.

Owner's words (2026-12-04, Zhratva «Discuss: Перегляд правок пілоту»): «Передай це ліду нехай думає що з цим робить»; «А чому менеджер взагалі мокапи малює? Це ж відповідальність обговорення»; «Срати мені на безпечність!!!! Якого хера воно вилазить мені тут!?!?!?!?!», «Якого хуя воно знов вилізло».
Notes: C:/Users/korov/.claude/rules-kit/notes.md, lines of 2026-12-04.

Four fixes proposed by L: Zhratva (causes by a sonnet reviewer, not yet checked here):
1. A design review session made the build Manager draw new-structure mockups. Cause: plugins/dev-kit/skills/project-lead/SKILL.md, «Build a designed screen» step 2 (review prompt) says only «pass each remark to the Manager». Proposed: a remark needing a structure no mockup draws is drawn by the review session (design-screen stage 1, designer pass, owner's «так»); the Manager only builds approved mockups.
2. Rejected looks were not added to the web-kit gallery; the main session opened PNGs itself. Cause: the same review prompt never says to load web-kit:design-screen. Proposed: its first item - load web-kit:design-screen before the first shot.
3. A board the designer still failed was shown to the owner. Cause: plugins/web-kit/skills/design-screen/SKILL.md about line 79-80 (remaining defects go to the owner) vs about line 136 (no variant the designer did not pass). Proposed at 80: a variant still failed after the 2nd iteration is not shown; the owner gets its open defects in words and one question.
4. Mockup helpers ran shell commands (sed -i, a delete) that raised permission prompts on the owner's phone. coder.md lines 19-21 already ban sed. Proposed: add the phone-prompt Why there, and briefs for mockup helpers allow only the mockup generator and web-kit-shot as shell commands. Note: dev-kit 0.1.175 (merged today) adds a hook that refuses rm -rf with a variable path; check what else raises the prompt (Claude Code's own check, plugins/dev-kit/claude-facts.md) and fix by the cause.

Also: branch gallery/pilot-rejections (commit 7a47e24, worktree C:/Users/korov/MyRepositories/ClaudeDevKit-wt-gallery-pilot) holds 5 web-kit gallery entries (3 rejected looks), not merged, unit tests did not finish. The entry «chevron over a short list» conflicts with the owner's later decision (a count+chevron toggle on «Не любиш» and «Смакує» for any count) and must be updated. Bring these entries into this branch (cherry-pick or redo), fix that entry, run the tests.

The Lead's decision: the four ideas follow the owner's own words, so no separate owner yes is asked; run rules-kit:edit-rules steps 1-2 and 4-6 for each and drop or change a fix whose cause does not hold, with the reason here.

Success criterion: each of the four fixes is applied in its home (or dropped with a checked reason), the gallery entries are merged into this branch with the conflicting one updated, the repo's lint and tests pass (or failures shown to be unrelated), versions bumped with release marks.

## Result (M, 2026-12-04)

- Fixes 1-3 applied as proposed (causes confirmed by a sweep): project-lead «Build a designed screen» steps 2-3; design-screen loop step 4.
- Fix 4 changed: the rm part is already covered by the 0.1.175 hook; the note (rules-kit notes, 2026-12-04) says the brief did not forbid shell edits, so design-screen's helper list now says every brief lists the allowed shell commands and no shell file edits. The sed ban stays only in coder.md and sandbox-builder.md (no copy). Not checked: the permission mode of the session that prompted.
- Gallery: 7a47e24 cherry-picked; chevron entry updated to the count+chevron toggle decision.
- Review (rule-reviewer): allow-list narrowed scope, wrong command name, stage 2 conflict, Why placement - all fixed.
- Versions: dev-kit 0.1.178, web-kit 0.4.13, routine marks.
- Spend: ~1% of the weekly limit, estimate; API: 0 USD.
- Tests: 1223 run; 2 failures (test_retro old statuses, test_spend retro-titled session) fail on main too, unrelated.
