# UI checks - who answers what, and shared browser rules

Read first by `web-kit:e2e-check` and `web-kit:visual-check`. The project's facts (URLs, ports, login,
screenshot folder, test-data marker, screen sizes) are in the profile `.claude/dev-kit.md`, section
`## e2e-check`; the skills and agents read it too.

## Who answers which question

The one table of web-kit's UI roles. The manager reaches the skills through the slots; the skills call
the agents.

| Question | Looks at | Skill (slot) | Agent | Answer |
|---|---|---|---|---|
| Does the scenario do what the feature says? | the running app, steps and expected results from the criteria | `web-kit:e2e-check`, scenario (`check-ui`) | `web-kit:ui-tester` | pass or fail per scenario |
| Can an ordinary user reach the goal, and what gets in the way? | the running app, the goal only; the mockup only after the walk | `web-kit:user-walk` (`check-usability`) | `web-kit:user`, mode live | goal reached or not, problems met with the user's hints, each marked fix in code or design change |
| Do the screens match the mockup? | headless shots of the running app and of one mockup board; no browser | `web-kit:visual-check`, mockup comparison (`check-look`) | `web-kit:designer`, subject built | matches or differs per phone |
| Does the layout hold up at the screen sizes? | the running app at the profile's widths | `web-kit:visual-check`, layout (`check-look`) | `web-kit:layout-checker` | defects per width |
| Is a freshly drawn board or a look variant clear to an ordinary user? | headless shots of the screens only, no app | `web-kit:design-screen` (`show-idea`) | `web-kit:user`, mode mockup | problems, guessed taps and questions per screen |
| May a board or a look variant be shown to the owner (the standard, the feature's rules, the approved mockup, no visible defects), and what fixes the user's findings? | the caller's headless screenshots, a headless shot of the mockup board, the UI design standard, the feature file, the user reports; no browser | `web-kit:design-screen` | `web-kit:designer`, subject board or variants | pass or fail per board or variant, each defect with its reference; a fix or "owner's call" per user finding |
| Build look variants in the design sandbox, or move a picked one into the real component | the sandbox and the real components; no browser | `web-kit:design-screen`, stage 2 | `web-kit:sandbox-builder` | per variant a URL, a one-line description and the selectors to shoot |
| Repair or report a failed or wrong headless shot (the caller runs `web-kit-shot` itself, `--board` for mockup boards) | the command's output, the URLs and selectors the caller gives | `web-kit:design-screen` and the callers of the shot rules | `web-kit:shot-taker` | per shot a PNG path, its size and caption, or why it fails |

`web-kit:user` is one ordinary user (onboarding in the profile section `## user`): mode mockup reads the
shots of a drawn board or of sandbox variants, mode live walks the app. When they disagree, the live app
wins. `web-kit:designer` lists every difference from the board; the user reports what got in its way and
uses the board only to say where each fix belongs.

## Shared browser rules

- **Consent, per kind.** A browser check needs the owner's separate, explicit consent for the current
  task, under the project's rules; approval to implement a change or to preview it is not consent.
  Consent is per kind: the scenario check, the user walk and the visual check each need their own yes,
  or their own line in a plan the owner approved (the owner's global rule "One yes per plan"). The
  owner's «так» to a screen's mockup is consent for all three on that screen (rule: `dev-kit:test-change`).
- **Scenarios come from the feature.** The scenarios and the user walk's goals come from the "Acceptance
  criteria" of the feature (found with `dev-kit-check-docs --who <path>`); a check that finds a rule the
  criteria miss reports it for the feature.
- **Always a subagent**, never the main session: it keeps screenshots out of the main context. The
  agents are the ones in the table above. This covers every browser action: a first check, a
  re-check after a fix (also when the report was a pass with an observation), and reaching a state for a
  screenshot (selecting text, clicking, saving, `javascript_tool`). It wins over the host's "do small
  checks inline"; a one-click check is still a subagent call. The caller only prepares data through the
  API or scripts and runs headless `web-kit-shot`; it never opens or drives the agents' browser.
- **Two browsers.** An agent drives the in-app browser (`mcp__Claude_Browser__*`) when the session has
  it (the desktop app; `plugins/dev-kit/claude-facts.md`, "`claude -p` and background sessions have no in-app browser; a design plugin's headless server's tools load with `--plugin-dir`"). A session without it (`claude --bg`, `claude -p`) uses the headless browser web-kit
  ships (`.mcp.json` of this plugin, tools `mcp__plugin_web-kit_headless__browser_*`, a private Edge with an
  empty profile per session); the check is never skipped for want of the pane. With neither, the session
  reports the check as not run (a Manager asks its Lead with `ПИТАННЯ`), never passes over it. The caller knows which one
  it has (its own tool list; subagents get the same), and with the headless one it adds these lines to every
  brief and names no screenshot folder or file names in it:
  - "Use the `mcp__plugin_web-kit_headless__browser_*` tools for the in-app ones your instructions name:
    `browser_navigate`, `browser_snapshot` (page text and element refs, in place of `read_page`, `find`,
    `get_page_text`), `browser_click`, `browser_type`, `browser_fill_form`, `browser_press_key`,
    `browser_resize` (width and height; no presets, so take the sizes from the profile),
    `browser_console_messages`, `browser_network_requests`, `browser_take_screenshot`, `browser_tabs`."
  - "The browser starts signed out. Native dialogs are not dismissed by themselves, whatever your
    instructions say about auto-dismissed dialogs: dismiss one with `browser_handle_dialog`, unless the
    goal is to confirm it."
  - "Screenshots are full size at any width, so you can read a whole wide page in one shot. Never pass
    `filename`, even when your brief names a folder or file names: a named shot comes back without its
    picture, so you would have to Read the PNG, and every image you Read stays in your context for the rest
    of the run. Without it the picture shows in the result, and the
    result's link gives the PNG's path (the hook `hooks/no-named-shot.py` refuses a named shot) under `%TEMP%/web-kit-headless`; never Read that PNG back (to look
    again, take a new shot). Report phone shots under **Screenshots** with that absolute path and wide
    evidence in the Shots list, as your instructions say."
  - "These in-app lines do not apply: `scale` and `zoom`, the 800 px cap and the overview-then-zoom reading,
    the Glob for `.jpg` files, presets and the reset to `desktop`. A narrow window here has no touch or
    phone user-agent emulation: say so once in the report when the check is at a phone width."
    (These lines go to agents that do not read the facts file; the behaviours behind them are in
    `plugins/dev-kit/claude-facts.md`, "Headless MCP browser: dialogs stay open; a screenshot with a filename returns
    no image and lands in the output folder" and "A narrow headless browser window has no phone emulation".)
  - For `web-kit:ui-tester` and `web-kit:layout-checker` only: `browser_evaluate` in place of
    `javascript_tool`.
  Why: background task sessions have no in-app browser, so owner-approved checks were skipped (Zhratva,
  2026-11-21 and 2026-11-22).
- **One browser.** All agents of a session share its one browser (the pane, or the session's headless
  one), so calls run one after another, never in parallel. One scenario, goal, board or profile per call.
- **One environment.** The project's frontend and API addresses are in the profile. For fresh API or
  worker code restart through the `run-app` slot, after the project's rules about processes the owner
  started. If the restart fails, report its output and stop.
- **Test data through the API.** Use the UI only for the behavior under test. The caller prepares
  fixtures, restores settings and removes test data through the authenticated API and passes the IDs to
  the agent; no page scripts around browser limits, no direct database writes. Record a baseline and the
  exact IDs created; mark records with the project's test-data marker where the scenario allows, and tie
  generated records without the marker to the exact id of the job or action that created them (the
  profile names the field). Delete only proven test-owned IDs, restore only settings the check changed,
  verify the API result. Data the owner asked to keep is not test data. Never expose credentials.
- **Screenshots go to the owner, and they must be readable.** The in-app browser's screenshot tool
  returns an image at most about 800 px wide whatever the viewport (`plugins/dev-kit/claude-facts.md`, "The
  in-app browser screenshot is at most about 800 px wide"). So an in-app shot of a wide window is for the agent's
  own reading (`scale` about 0.5 there), never for the owner. A headless-browser agent shot ("Two browsers") of a wide window is
  readable, yet the owner still gets only section shots from `web-kit-shot`, never a bare wide window. For a phone width the in-app shot is
  readable and goes to the owner as it is.
  - **Wide screens (tablet and up): headless capture.** Agent shots of a wide window are not sent. The
    agent ends its report with a **Shots** list, one line per shot: `name | URL | steps | CSS selector of
    the section | caption`. The URL and the steps are only what reaches that state again from a fresh
    browser, read-only (open a page, click a tab; nothing that saves). The selector is the smallest block
    that holds the result (a section, a dialog, a form, an open item, a row), never the whole page and
    never a column, pane or card that wraps other sections. A small piece (a chip, a badge, a button, one
    cell) is never shot alone: shoot its parent block (its row, field or card), so its size against its
    neighbours shows; when that parent is too big to read the piece, shoot the piece with a `margin` of the
    page around it (about its own height, at least 16 px). The one exception: when the difference shown is
    the page layout itself (a variant changes column widths or the order of panes), the shot is the app's own
    frame (the selector the profile names), never the bare browser window with its empty side margins, and the
    spec sets `"fitHeight": true`, so a page shorter than the window ends where its content ends instead of
    showing tall empty panes. The Shots line says "whole page: layout differs". This holds for every spec,
    the caller's own included. If the profile has no sign-in steps, the agent lists the sign-in form's selectors too.
  - **Phone widths (under 768 px): one window per PNG.** A headless shot of a whole phone screen (not a piece or
    its parent block) has no selector, no `fullPage`
    and no `fitHeight`: each PNG is exactly the window (for example 375x812), as a phone shows it, fixed bars
    at its edge. A long page is several shots, each after a `scroll` or `scrollTo` step, or one shot with
    `"screens": true`; never a stitched page and never the app frame as selector. Why: a mobile page
    once came out as one tall image with the tab bar in its middle.
  - **The caller captures** (headless only, never the in-app browser). The agents have no shell, so the
    caller gets the spec and runs `web-kit-shot --spec <spec.json> --out <screenshot folder>` (format
    at the top of `scripts/capture.mjs`). **Saved specs:** for an app screen it first looks in the spec
    folder the profile's `## e2e-check` names: it runs the saved spec of that screen or adds the missing state, updates a
    selector that no longer gives the asked piece, and saves a new screen's spec there. With no such folder, or for a
    design sandbox variant, the spec is a throwaway file. Why: a spec written anew for each request was slow.
    The command renders the same URL in a throwaway headless Edge or Chrome at the
    profile's window size and device scale (the screen's OS display scaling; the window size is in CSS pixels, not the monitor's physical pixels) with no profile of the owner's, and stops it
    afterwards. The caller may hand the capture to `web-kit:shot-taker`. The password is typed from its file (`"@<path>"`), never put in a spec or a message.
    The command prints each PNG's path and pixel size. Someone opens each PNG and checks that the section is not
    cut off, that its text is legible at 100%, and that the content fills most of the image: a shot that
    is mostly empty background gets a smaller selector and is captured again before sending. That is
    `web-kit:shot-taker` or the agent that judges the shots, never the session the owner talks with: in the
    phone app every image that session opens shows in the owner's chat (`plugins/dev-kit/claude-facts.md`, "An image the main session opens with `Read` shows in the owner's phone chat; one a subagent opens does not"). If it
    fails, or a state cannot be reached from a URL, say so and send the agent's in-app shot marked
    "low resolution", never as the proof.
  - **Mockup boards: `--board`, no spec.** The caller runs `web-kit-shot --board <board.html> [--screens d1,u3]
    --out <folder> --profile <path to .claude/dev-kit.md>` itself after every rebuild of the board. One headless
    page load, one `<id>.png` per screen frame (found by the `data-screen` attribute the generator writes,
    cropped without caption, arrow or note), one printed line per file: path, pixel size, id, branch title, step,
    caption. The caller never writes selectors for a board. It calls `web-kit:shot-taker` only when the command
    fails or a shot comes out wrong (cut off, illegible, empty); the shot-taker repairs it or reports why. Format:
    top of `scripts/capture.mjs`.
  - **Send** every image so it can be told apart on its own (`display: render`), in logical blocks (the
    owner's global rule on pictures): a block is one item (a question, a scenario, a board branch, the states
    of a check-look report). Every image goes in its own `SendUserFile` call (one call has one caption, which a
    hook prints on the picture), each caption in the one-line form of agent-kit's rules ("Answering"), naming its variant, state or scenario step
    (`*[2. Варіант А, компонент другим рядком (легше читати)]*`), never one shared caption over several images; a close-up also names
    what it zooms on and its variant. The chat reply does not repeat the captions; the screenshots carry the
    detail.
  - **Mockup and result: one picture.** A mockup shot and the app's shot of the same state go as one image,
    made with `web-kit-pair --left <mockup.png> --right <app.png> --out <file.png>`
    (equal height, each half one whole window, «Мокап» bold and centred over the left half, «Зроблено» over
    the right, no title line; format at the top of `scripts/pair.mjs`). The `SendUserFile` caption, which
    the agent-kit hook prints on top at the labels' size, says the state in the owner's words and,
    when the designer found a defect on it, what is wrong there, in brackets; never "mockup" or "built" (the half labels say that). Shoot the built half at the mockup's frame
    extent, never cropped to one block (a lone block reads as an empty screen). Pairs go one `SendUserFile`
    call per picture. Never write a one-off image
    script for this.
  - **More than two items: each item by itself.** When a result has more than two separate items with
    screenshots (branches of a board, defects, scenarios; the variants of one look choice are one item), each item stands by itself: its
    line over its pictures, as short as agent-kit's rules ("Answering", "Order with pictures") say, then its own `SendUserFile` calls, one per picture, then the next item. No text or
    image of one item stands among another item's; what does not fit in the line, and a closing question, comes in the last text, after the last item.
    Why: with all images at once the owner cannot tell which text belongs to which picture (owner,
    2026-11-13). The rule holds from the next delivery. When the owner gives it (or a "fix yourself" /
    "виправся" after it) about a delivery already sent, write the rule down and send nothing again; a
    re-send needs the owner's explicit ask.
  - **A look choice: at most four pictures of one screen.** The choice between looks of a built screen or of real
    components (not between mockups that differ in structure) is shown as one set of one and the
    same screen, shot at the same state, size and piece: first how it was, then the recommended look, then at most two
    more variants. The other variants and the other screens stay in the live sandbox (its popup or their URLs) and are
    shown only when he asks. With nothing before it (a new screen) the set starts with the recommended look. Why: a dozen
    pictures in one turn were spam, and one look alone gave nothing to compare.
  - **One set per answer.** Every image has a caption. All images of one answer are sent in that
    answer's turn, after every one of them is ready (and reviewed, where the designer applies), never one now
    and another later. Captions have a number only in a set the owner chooses from (agent-kit's form), in
    the order the reply names them, except with more than two items: then the item's number sits only in its line over the pictures and never in the captions or titles inside, so one item never reads as two (the pictures of a choice inside an item keep the numbers he answers by) (owner,
    2026-11-13). Within
    one answer the reply never points to an image from an earlier message: it sends that image again in
    the new set. This is about one answer, not about a later turn: the images of a finished result that the
    owner already has are not sent again unless the owner asks. A new question or proposal about a look is not
    a finished result: it carries its picture every time (`web-kit:design-screen`, "Show to the owner").
- **After the report**, clean up what the check itself created, as above, and report any record or setting left behind. A standing fixture the owner's ongoing work still uses (the running app, the project's test draft) stays until the owner says the work is done. If a report is
  unclear, or you fixed code because of it (a fail or an observation), send the agent a follow-up or a
  rerun of that scenario rather than driving the browser yourself. If a state for a shot cannot be
  reached from a URL and read-only steps, prepare it through the API or ask a subagent to reach it, or
  send the agent's in-app shot marked "low resolution"; never drive the page yourself.
