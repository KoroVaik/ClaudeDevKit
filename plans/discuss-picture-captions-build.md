# Build notes: picture captions

Builds «Owner's approval» of [discuss-picture-captions.md](discuss-picture-captions.md). For the Manager; the owner's
points there are the source of truth.

## Done on branch c/discuss-picture-captions

- `plugins/agent-kit/hooks/picture-caption.py` + `hooks.json` entry (PreToolUse, matcher `SendUserFile`), tests
  `tools/tests/test_agent_kit_picture_caption.py` (6, pass). Points 1, 2, 2a. Not yet tried in a real session: check
  that `SendUserFile` takes the hook's `updatedInput` (send one picture with a caption; the owner sees the strip on
  the phone) before release. No version bump, no docs yet.
- Facts in `plugins/dev-kit/claude-facts.md` updated (phone shows no captions; a picture replaces the text before it;
  main-session `Read` duplicates a picture on the phone, a subagent's does not). The main checkout holds an
  uncommitted older edit of the same file (entry «Captions of several images sent in parallel...»): it was folded in
  here, so that main-checkout change can be dropped.

## Left to build (rule edits through the `edit-rules` slot; sweep by rules-kit:rule-reviewer, drafts unchecked)

Base-plugin rule: agent-kit's `rules.md` names no dev-kit file; state facts inline.

- E1 `plugins/agent-kit/rules.md` ~84-90, the "Pictures go..." bullet (points 3, 4, one picture per call): open with
  "Pictures go as separate files, one picture per `SendUserFile` call (one call has one caption), in logical blocks,
  never one stitched sheet."; replace "Context the picture needs ... since some clients drop the text written before
  tool calls;" with "... since the phone app shows no captions and a picture replaces the text written just before it;
  a hook prints the caption on the picture and refuses a picture with no caption."; append "The turn's final text
  repeats the numbered list of that turn's picture captions. To look at a picture before sending it, have a subagent
  open it, never your own `Read`: it shows the picture to the user as a duplicate." Drop "one send per block".
- E2 `rules.md` ~133-135 (point 5), sharpen in place: "A reply says only what the user must see or do now: no reason
  why unless asked (the advice line and a rule proposal carry theirs), no history of what was sent or tried, no run of
  item names (a group goes by one phrase; the picture-captions list aside)." then the existing text. "Reason" here is
  the why of the session's own steps; the verdict bullet's key facts stay.
- E3 `rules.md` "Rule edits" ~213-218 (point 6): add a paragraph for a reply that also holds a topic question: topic
  question(s) under `{{templates.topic}}` in place of `{{templates.question}}`; a line `---` with blank lines around
  it; `{{templates.rule_title}}` with `{{templates.rule_why}}`, `{{templates.rule_how}}` and the rule-edit question as a
  numbered item with its advice line; numbering runs on; the reply ends with `{{templates.accept_both}}`; a bare yes
  answers both, «1 так, 2 ні» each. A lone rule proposal keeps today's form (owner agreed only the two-part case).
- E4 `rules.md` ~185: add "the two-section form of "Rule edits"" to the forms that keep their own form.
- E5 `rules.md` ~368 Message forms table: question row "(with a rule proposal: {{templates.topic}}, "Rule edits")".
- E6 `plugins/agent-kit/values.json` `templates`: `topic` "**Topic: <the topic in a few words>**", `rule_title`
  "**New rule**", `rule_why` "Why: <why the rule is needed>", `rule_how` "How it will be: <one example of the
  result>", `accept_both` "**Do you accept my advice on both?**".
- E7 the owner's `C:/Users/korov/.claude/agent-kit.json` `values.templates` (global; edit through `edit-rules`,
  commit in that folder's local git): `topic` "**Тема: <тема кількома словами>**", `rule_title` "**Нове правило**",
  `rule_why` "Чому: <чому потрібне правило>", `rule_how` "Як буде: <один приклад результату>", `accept_both`
  "**Приймаєш мої поради до обох?**".
- E8-E10 web-kit: `browser-checks.md` ~137-141, ~150, ~163 and `skills/design-screen/SKILL.md` ~135-139: one picture
  per call (no shared caption over several pictures in one call); the per-variant line list is the captions list.
- E11 broken pointers: `browser-checks.md` ~124-125 and `design-screen/SKILL.md` ~33 name the facts heading "Every
  image the main session opens shows in the owner's phone chat": now "An image the main session opens with `Read`
  shows in the owner's phone chat; one a subagent opens does not". `claude-facts.md` ~109 points to `browser-checks.md`
  "Roles": that heading is in `design-screen/SKILL.md`.
- E12 `claude-facts.md` ~128: "planned ... not built" -> built, `plugins/agent-kit/hooks/picture-caption.py`; tested
  only after the real-session run.
- Readers: `plugins/agent-kit/hooks/word-caps.py` ~71 `QUESTIONS_RE` must also take a title starting with the text of
  `templates.topic` before "<", and treat the turn's captions list as outside the list cap (test in
  `tools/tests/test_word_caps.py`; doc `docs/features/keep-replies-within-the-word-caps.md` ~12-15);
  `plugins/rules-kit/scripts/talk.py` ~60 `QUESTION_BLOCK` same title (low priority); hook lists in
  `rules-subscription.md`, `plugins/agent-kit/README.md`, `docs/tech/hooks.md` get the new hook.

Settled by the talk session (not owner points): web-kit's "one message per item" stays (the stamped caption covers
the phone); a mockup pair's drawn title may repeat in the strip, acceptable.

## Build result (2026-12-16)

- E1-E12 and the readers built; reviewer findings fixed (captions list keeps no cap; one call per picture in the
  per-item delivery; `rule_how` is the example; the two-section form wins over the batch limit).
- Real-session check: the hook loaded from this worktree's local settings refused a send with no caption and
  delivered the stamped copy of a captioned one. Not checked on the phone (needs the owner).
- The owner's `agent-kit.json` got the five Ukrainian templates; that file is ignored by his `.claude` git, so it
  has no commit.
- Spend: ~0.3% of the weekly limit, estimate; API: 0 USD.
