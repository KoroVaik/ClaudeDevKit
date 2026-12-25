---
name: design-screen
description: Use when a screen or flow is designed with the owner, in two stages. Stage 1, structure - the owner asks to draw, sketch or mock up a screen or flow ("намалюй мокап / флоу / екран"), proposes or asks about a visual change that adds a new block, order or flow, discovery or brainstorming needs a visual of a flow (the `show-idea` slot), or the agent itself is about to put a visual proposal, a restored piece or a choice between looks to the owner. Stage 2, polish - the owner remarks on the look of a built screen polished on real components in the design sandbox (too big, clumsy corners, a screenshot with an arrow drawn on it - "зроби менше", "спробуй інакше", "бери варіант Б", "чип здоровенний", "радіуси кострубаті"), or picks a variant shown from it. Not for building the screen itself (`dev-kit:coder` helpers do that from the approved design) and not for checking that a scenario works (that is e2e-check).
---

# Design screen

One loop for designing a screen with the owner, in two stages:

- **Stage 1, structure:** a low-fidelity mockup board decides which blocks a screen has, their order, the
  words and the kind of each mark. It ends with the owner's «так» to the mockup, recorded in the feature
  file. Read [stage1-mockup.md](stage1-mockup.md) and the spec format [spec-format.md](spec-format.md).
- **Stage 2, polish:** after the screen is built, the look is settled on real components in the project's
  design sandbox: only what the mockup leaves open (sizes, corners, spacing, line breaks) and what the
  owner's remark names. Read [stage2-sandbox.md](stage2-sandbox.md). A remark that turns out to be a
  structure question (another block, another order) stops stage 2: say it in one line and go back to
  stage 1.

A «Design:» session (the owner's live work in the project's design sandbox, `dev-kit:project-lead`, "Start a
«Design:» session") replaces stage 2 for that work: the session edits the code while he watches, and the loop below
runs once on his «так» to a page, not before each show (the levels and the mix of pictures below are judged before he sees them). Drawn mockup boards stay for talks outside a sandbox.

Read only the side files of the stage that runs. Read the profile section `## design-screen` of
`.claude/dev-kit.md` if it exists: the mockups folder (default `docs/mockups`), the reference spec, the
design standard, the language of the screen text, the sandbox (URL, port, data sets, checks), the app frame
selector, the window size and device scale of the shots, and the project's other specifics. It overrides
the defaults here.

dev-kit names this skill only as the show-idea slot's skill: its "mockup stage" is stage 1 here and its "polish
stage" is stage 2. The «Discuss:» talk that shows a built screen (`dev-kit:project-lead`, "Build a designed screen", step 4)
loads this skill before its first shot, and its other questions go one at a time as "Show to the owner" says.

## Roles

The main session (the one the owner talks with) decides, writes briefs, makes small spec edits, commits and
writes the message to the owner. It never opens a PNG itself: every image it reads shows in
the owner's chat (`plugins/dev-kit/claude-facts.md`, "An image the main session opens with `Read` shows in the owner's phone chat; one a subagent opens does not"). The evidence is the designer's verdict and the size `web-kit-shot`
prints; a shot that may be cut off, empty or illegible goes to `web-kit:shot-taker`, which opens it and reports.
Why: owner, Zhratva, 2026-11-20: a spot-check picture reached the chat beside a numbered set of two. Agents
run one after another, with the full brief each time (they remember nothing).

- `web-kit:user` (sonnet), «користувач»: a fresh ordinary user, mode mockup (PNGs only, no browser).
- `web-kit:designer` (sonnet), «дизайнер»: the design standard, the feature's rules and the mockup; never
  edits.
- `web-kit:shot-taker` (haiku): stage 1, only when `web-kit-shot` fails or a shot comes out wrong; stage 2,
  takes the sandbox shots from a list.
- Stage 1: `dev-kit:coder` (opus) for bigger spec changes, `dev-kit:investigator` and `dev-kit:reviewer`
  for the facts and nothing-lost checks (stage1-mockup.md).
- Stage 2: `web-kit:sandbox-builder` (sonnet), modes `try`, `fix`, `apply`, `sync-mockups`.
- Every helper brief here lists the shell commands the helper may run: `web-kit-mockups`, `web-kit-shot`,
  `web-kit-pair`, `dev-kit-check-docs` and the profile's checks its mode needs; no `sed`, delete or other file
  edit through the shell: files change by Edit and Write. Why: a helper's `sed` edits raised permission
  prompts on the owner's phone.

A tool without subagents or headless shots skips the loop and says so in the hand-over.

## Shots

Headless only; the loop never opens the in-app browser. A board is shot with
`web-kit-shot --board <board.html> --out <folder> --profile <profile path>` (one PNG per screen id, no
selectors; `--screens d1,u3` for some), run by the session itself after every rebuild. Sandbox pages are
shot from a spec (`web-kit-shot --spec`, stage2-sandbox.md). The rules for selectors, size and
sending are in [browser-checks.md](${CLAUDE_PLUGIN_ROOT}/browser-checks.md), "Screenshots go to the
owner"; the format is at the top of `scripts/capture.mjs`.

## The loop before each show

Before the owner sees a board or a set of variants:

1. **User walk.** A fresh `web-kit:user`, mode mockup, once per branch of the board (stage 1) or per
   variant (stage 2), each a fresh run. The brief holds only what the user would know: the onboarding
   text and the report language from the profile section `## user`, the one-line feature announcement
   (it names neither the screen nor the control), the real-life situation (what just happened, where you
   are, what you want; no screen names or button labels; the same text the feature's «Approved design»
   keeps), and the PNG paths of the screens in path order: each screen frame alone, no board title,
   caption, note or arrow. Add the shots of today's screen only when the feature changes an existing
   screen. Never pass captions, notes, decisions, file paths of specs or reasons.
2. **Designer review.** `web-kit:designer` gets the same PNGs, the board spec (stage 2: the board region
   shot too), the design standard, the feature file, the deliberate differences and every user report.
   In stage 2 and in a «Design:» session it also gets the shot of the look before the change, labelled "today, not a
   variant", and judges each part that vanished (its check 1a). When the screen has no approved mockup, it also gets the shot of
   the approved screen one step earlier in the flow, if there is one, labelled "approved neighbour, not a variant" (its check 1).
   The brief also gives the paths of the plugin's `gallery/README.md` and `catalogue/README.md`
   (`${CLAUDE_PLUGIN_ROOT}`). It returns the defects (standard, visible flaws, real samples, mismatches with the
   feature's rules), the closest gallery entries, and one concrete fix for each user finding and question, or
   "owner's call" with the reason.
3. **Apply.** Before applying a designer's fix or passing its remark to the owner, the session checks that the fix
   follows from the problem it names and undoes no owner decision recorded in the spec's `authorNotes` or the
   feature's «Approved design»; a fix that fails is dropped, or goes to the owner only as an "owner's call" naming
   that decision. The session applies the fixes: a small change with Edit, a bigger one through a fresh
   `dev-kit:coder` (stage 1) or `sandbox-builder` mode `fix` (stage 2); a catalogue entry the designer
   recommended is drawn by copying its `blocks` and filling them with real data. Rebuild, shoot again. A fix the
   designer proposed (a new or changed block, tone or look) is then judged by a fresh `web-kit:designer` run
   with the same brief and the line "this look is another designer's fix; judge it as a new look"; one it fails
   is not shown. Why (`docs/features/check-the-look-by-references.md` of the plugin repo):
   the bulky block under a photo was the designer's own fix and nobody checked it.
4. At most **2 iterations** of steps 1-3. What remains on a passed look ("owner's call" points, user
   questions without a fix) goes to the owner with the show, each by the show rules below. A board or variant the
   designer still fails after the second iteration is not shown as it is: the session draws the fix of its remaining
   defects, a fresh `web-kit:designer` judges it as a new look, and the owner gets that picture with its question; its
   caption says what changed, never that the designer failed the earlier look. A fix that still fails is shown with
   its defect named in plain words in the caption, a named exception to "Take no variant to the owner that the
   designer did not pass", since a look question never goes to the owner in words only. A stage 2 variant is not a
   board: one that fails twice is still dropped with the one line of `stage2-sandbox.md`, step 4. Another exception: a variant that draws the
   owner's own idea is shown even when the designer fails it (see "Show to the owner").

A point that comes back from a second fresh run is never closed with "the docs require it": before the next
round find in the code or data what the thing does and who uses it (for a field: where its value goes), and
give the owner that result with the point. If no reason is found, the point goes to the owner as an open
question, not as a decision to keep. A fix that would change a feature rule (a column removed, a field
renamed) is never applied in the loop: it is an "owner's call".

While the owner tunes a look round by round (a shade, a size, a spacing of elements the designer already
passed), skip the loop and run it once when the series ends, before the commit. Anything new drawn mid-discussion
(a screen, a popup, a state, a control, a block, a tone or a button kind the board did not have) goes to
`web-kit:designer` before the owner sees it, even when the user walk is skipped. Why: new popups
and a tab switcher once reached the owner without the designer, with a broken label; the designer approves first.

A request that points at pictures the owner already saw (a mix of two, «like the second but ...») is never such a small
tuning, also in a «Design:» session. Before the result goes out, `web-kit:designer` gets the shots of the named
pictures, the result's shot and the owner's words verbatim, and passes it only when what he asked to keep, change or
drop reads so to the eye. A mix is judged by how it looks, never by its values. A result that fails is fixed and judged again,
at most twice; if it still fails, it goes to him with what is wrong named in the caption. Why: averaged colour values once gave a mix that looked like only one of its sources.

Levels of one look a «Design:» session made for a vague word of his («синьоватим», «менше»; `dev-kit:project-lead`, "How a
«Design:» session works") are not such a tuning either: before they go out, one `web-kit:designer` run, subject "variants", gets the
shots of all levels, today's look and the design standard, with no user walk, and names each level's risk (contrast, a meaning
the colour already has, a clash with a neighbour). The session drops the ones with a risk.

Once the screen is built, the live app is walked by `web-kit:user` in mode live (`web-kit:user-walk`); its
remarks outrank the mockup walk.

## Show to the owner

- **Show, do not describe.** While a screen or a visual idea is discussed, draw it (a temporary board, a
  variants board or sandbox variants) and send the pictures instead of explaining the change in text. A
  temporary mockup is not a code or doc edit, so the global "yes before edit" does not apply to drawing it:
  when the owner proposes a visual change, draw it at once, never ask "redraw?". Exception: an opinion question about a look
  («як гадаєш?», «чи не завузько?») first gets a checked verdict in words (agent-kit's rules, "Check before you act or agree"); a
  drawing goes with it only when it helps him judge, and a verdict to leave the look as it is needs no drawn variant (this wins over the
  two bullets below). His proposal with no such question is drawn at once with the verdict beside it (in a «Design:» session its own rule sets when a trial is made:
  `dev-kit:project-lead`, "How a «Design:» session works", "Small steps"). A change the owner himself
  asked for is shown with no «робимо?»: his reaction to the picture is the answer; ask only about a detail the
  mockup leaves open (a wording the spec leaves open; whether a part starts folded follows dev-kit `slots.md`, section "Screen parts by
  rank"), and with none left the show asks nothing.
- **Every visual proposal or choice is drawn**, whoever raises it: the agent's own idea, a point of the
  loop, a piece to restore, a choice between options (save flow, button tone, marker colour, a yes/no on
  how something looks). A yes/no becomes "as now" against "changed". Never put it as text, a bullet list or
  a words-only option list ("Варіант 1 / Варіант 2", "зробити X жовтим?", "повернути ці п'ять речей?"). Only
  a question with no visual side (a rule, a scope, a name) is asked in text.
- **A given solution is judged as a user.** Every idea or ready point (the Lead's topic, the owner's idea,
  also a wording or a layout point given mid-session) is not only drawn: each gets the session's own user view, with
  the recommendation resting on it, and a better layout the session sees
  is drawn as its own variant beside the given one, saying where it differs (`dev-kit:discovery-round`, step 4,
  sets the rule). That variant passes `web-kit:designer` like anything new, and its choice is the one question the
  show may ask even for a change the owner asked for (an exception to the two no-question rules here).
- **The question carries its picture** in the same message, even when the owner saw that picture earlier:
  no-resend covers only re-delivering a finished result, never a new question. Never write "you saw", "як ти
  бачив" or "on the earlier shots" about anything not on screen in this message. For this case the rule wins
  over the global question format (no bracket example, no batch of text questions, no "Раджу погодитись" list) and
  over every no-resend rule (the global "never re-send", "One set per answer" in browser-checks.md).
- **Delivery.** A board goes as a file attachment (in Claude Code: `SendUserFile` with `display: render`; how it opens: `plugins/dev-kit/claude-facts.md`, "A board sent with
  `SendUserFile` and `display: render` may not show as a page"), and the page carries its styles inside, so send the file from
  the mockups folder as it is. Do not open the browser pane yourself. Shots go **one `SendUserFile` call
  per image**, each with its own numbered caption in agent-kit's one-line form ("Answering"), naming what differs on screen; never one call or one
  shared caption over several images (close-ups and whole-page shots too). The one exception: a mockup and
  its built result of one state are one picture (`web-kit-pair`) with its half labels drawn on it, also
  one call per picture. Sending, blocks and numbering follow browser-checks.md,
  "Screenshots go to the owner".
- **Designer findings go with their shots.** When the designer's findings themselves go to the owner, send each shot
  that has a finding, its caption naming in plain words what is wrong on it; findings never go as text only. Send them
  before fixing, while the shots still match the screen. This does not apply to the loop before a show: there the
  defects are fixed first.
- **The text** does not repeat the picture captions: it is, under a set of pictures, agent-kit's one conclusion line, then one question, with the advice line «(раджу так, бо
  <reason>)» under it in the question form of the user's rules; never a recommendation line above the question.
  A look choice of stage 2 is at most four pictures of one screen (browser-checks.md, "A look choice").
  Weak spots of the recommendation go into that advice line; a note that the pick
  changes a feature rule goes into the question's brackets. This is stricter than the global report list
  and wins over it: no other items, notes or arguments, no process words (built, sent, committed).
  A show asks at most one question (none for a change the owner asked for and left nothing open in), with its own pictures, and opens with a counter «Питання N/M» (M may grow when
  a new question comes up). When several visual questions are open, ask the first; ask the next only after
  the owner answers. This is `dev-kit:discovery-round`'s one question per message, with pictures and a counter.
  Why: three questions with eight pictures in one message left the owner unable to tell which
  picture went with which question; the counter shows how many are left.
- **A rejected look goes to the gallery.** When the owner rejects a look the designer passed, the session that
  showed it adds, in the same turn and with no step from him, an entry to the plugin's gallery: the look redrawn
  as neutral mockup blocks (the plugin repository is public: no screenshot, real names or project text) with his
  words why, as `gallery/README.md` of the web-kit plugin says. It is written in the plugin repo, never in the
  installed copy, by the route of `dev-kit:manager`, "Exception: a project's own kit plugin". Why: owner, 2026-12-03 (same feature file): rejections are added by the sessions themselves.
- Take no variant to the owner that the designer did not pass. The designer filters; it does not choose,
  and neither does the session: the recommendation is a reasoned line, the owner picks. Exceptions: the drawn fix of a board
  that failed twice (step 4 of the loop), and a variant that draws the owner's own idea (one he proposed in his words), which is always shown, even when the designer fails
  it; its caption names it as his idea and names its defect in plain words (e.g. «3. Варіант В, твоя ідея (назва страви
  обрізається)»). Why: owner, 2026-12-17: he asked to see his ideas drawn; the session
  dropped them after the designer failed them, and he asked where they were.
- The reply follows the project's chat rules (language, length).
