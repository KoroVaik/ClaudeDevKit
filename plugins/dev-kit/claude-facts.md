# Claude facts

Before relying on how a Claude app behaves (sessions, Remote Control, background runs, hooks, the desktop or phone
app), read the matching section of this file.

How the Claude apps, models and API behave in practice, from official news and from what sessions met: the desktop and phone apps, claude.ai,
Remote Control, background sessions, headless `claude -p`, plugins and hooks, subagents, the shell under Claude
Code. Facts only, no rules: a rule that relies on a fact keeps what to do and links here.

Last re-check: 2026-12-30 | Claude Code: 2.1.358

## How to use

- Find the section of the app or area you rely on and read its entries.
- `checked`: trust it. `doubtful`: a hypothesis; check it before you build on it. `outdated`: no longer true.
- Met a quirk and used a workaround for it, and it is not here or behaves otherwise: add one line, no subagent
  and no message, with the report command of the `retro` slot's skill (`slots.md`), text `claude app: <app>: <what
  happened>; workaround: <what you did>`.
  Errors of tools (a failed send, a refused launch) are collected by the daily scan by themselves.
- Only the `dev-kit:facts-keeper` agent edits this file. The ClaudeDevKit retro hands it new findings and has it
  re-check the facts weekly and after a Claude Code update. It also hands it the daily new lines of the official
  Claude news sources; a text copy of each source page is in `docs/claude-news/` of the plugin repo, and an entry from
  news names its source page and copy file in `Seen:`.

Why: owner, 2026-11-23 (`docs/features/keep-claude-app-facts.md`): official docs say almost nothing about these app
behaviours, they were scattered over skills, scripts and notes, and one fact had two contradicting wordings.

## Entry format

    ### <short plain title>
    - What happens: <the behaviour, with the exact error text if any>
    - Workaround: <how it is got around, or "none">
    - App: <app or area> | Claude Code: <version or unknown>
    - Seen: <YYYY-MM-DD> | <how it was checked: live test, error text, owner's report> | <project, session>
    - Re-check: <command or steps> | safe | owner-only
    - Status: checked | doubtful | outdated (<YYYY-MM-DD>)
    - History: <older behaviour or sightings, optional>

One entry per behaviour. A newer direct observation replaces an older one; the older goes to `History`.

## Desktop app

### The desktop app folds a turn's tool calls into one line
- What happens: In the desktop app the tool calls of a turn show as one folded line, and the text of the turn shows below it.
- Workaround: none.
- App: desktop app | Claude Code: unknown
- Seen: date not stated | check not stated | project-lead skill, start status
- Re-check: look at a turn with tool calls in the desktop app | owner-only
- Status: doubtful

### A lead is not a local session in the desktop app, so the owner cannot type a `!` command in its chat
- What happens: The owner cannot type a `!` command in the chat of a lead (or of PC Service). From the phone app a `!` message arrives as a plain message. In the desktop app a lead is not a local session.
- Workaround: none for the owner; an agent can run the command for him (see `plugins/dev-kit/skills/project-lead/SKILL.md`, "Hard bans").
- App: desktop app, phone app | Claude Code: unknown
- Seen: 2026-11-21 | owner's report, not re-seen | ClaudeDevKit, hard-ban approval
- Re-check: type `!echo hi` in a lead's chat in the desktop app and from the phone | owner-only
- Status: doubtful

### `claude stop <id>` fails when the session is open in an app window
- What happens: `claude stop <id>` fails when the session is open in a window of the desktop app.
- Workaround: none known; what the lead does when a stop fails: see `plugins/dev-kit/skills/project-lead/SKILL.md`, "Take over a session the owner started".
- App: desktop app | Claude Code: unknown
- Seen: date not stated | check not stated | project-lead skill, stopping a session
- Re-check: open a throwaway session in the app, run `claude stop <id>` | owner-only
- Status: doubtful

### Desktop app data layout
- What happens: Sessions are `local_*.json` files under `%LOCALAPPDATA%/Claude-Data/claude_pzs8sxrjxfjjc/claude-code-sessions/<accountUuid>/<orgUuid>/`. The CLI writes `~/.claude/sessions/<pid>.json` with a `cliSessionId`. The app shows the statuses `blocked`, `completed` and `review_ready`.
- Workaround: none; `list-sessions.py` of the watcher reads this layout.
- App: desktop app | Claude Code: 2.1.346
- Seen: 2026-11-15 | read of the folders ("Layout of the desktop app data checked on 2026-11-15"); re-check 2026-12-10 (2.1.341): `list-sessions.py` still lists the sessions with statuses (closed, idle, review_ready, completed, blocked); re-check 2026-12-13 (2.1.346): same folders and fields, statuses completed, blocked, review_ready; the script lists only sessions not marked `isArchived` (1 of 641 files that day); re-check 2026-12-15 (2.1.347): the script runs and lists a session as idle + review_ready; re-check 2026-12-16 (2.1.348): the same; re-check 2026-12-17 (2.1.351): the script runs, idle + review_ready | ClaudeDevKit, watcher
- Seen: 2026-12-18 (2.1.352) | the script runs, lists closed + review_ready and idle + review_ready | ClaudeDevKit, retro
- Seen: 2026-12-19 (2.1.353) | the script runs, lists closed + blocked, closed + review_ready and idle + review_ready | ClaudeDevKit, retro
- Seen: 2026-12-23 (2.1.357) | the script runs, lists idle + blocked, closed + blocked and closed + review_ready | ClaudeDevKit, retro
- Seen: 2026-12-25 (2.1.358) | the script runs and answers "no desktop sessions"; the folders hold 646 `local_*.json` files, every one marked `isArchived` | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | the script answers "no desktop sessions"; 646 `local_*.json` files | ClaudeDevKit, retro
- Re-check: `python -I -X utf8 <watcher plugin>/scripts/list-sessions.py` | safe
- Status: checked

### The desktop app lists every chat file of the last 48 hours
- What happens: The session list of the desktop app also shows each chat file `~/.claude/projects/<dir>/<session id>.jsonl` written in the last 48 hours that no session record of the app owns (see "Desktop app data layout"), under its `customTitle`. `"sessionKind":"bg"` in the file does not exclude it, so the chat a `/clear` leaves and the chat of a closed background session each show as a row. A file `~/.claude/projects/<dir>/<session id>/archived.json` with `{"archived":true,"at":"2026-12-29T12:01:57.335Z","by":"sdk"}` (UTC, `at` later than the chat's last write) takes the row away; the app writes the same file when the owner archives a row. No app restart is needed (seen live; how many minutes after the mark the row goes was not seen). By the code (the details not tested live): each `listCliSessions` call of the page lists the files anew (file list cached 5 s at most) and reads `archived.json` uncached, so a mark counts at the next look, and one written before the first look makes the row come as archived; how often the page asks is not known. Also by the code: the mark counts while the chat's last write is not later than `at`; after a later write it stops only when the chat holds a typed (or queued) message later than `at`, not for bookkeeping or tool results. `at` is a date with offset, read with `JSON.parse`, so spaces do not matter. The app also hides by itself a chat with a `{"type":"continued-in",...}` row (`continuedInSessionId` or `clearedIntoSessionId`) and no later typed message or finished answer; the chat left by the watcher's `/clear` resume had no such row in its last lines (one file seen).
- Workaround: `plugins/dev-kit/scripts/old_chats.py` writes the mark for old background chats, in the compact form.
- App: desktop app 20.10192.1.0 | Claude Code: 2.1.358
- Seen: 2026-12-29 | the mark: live test with the owner, the row went after an app restart; 2026-12-29 the 48 hours: read from the app's code, not tested | ClaudeDevKit, L: ClaudeDevKit; 2026-12-31 | app code read, not tested: `app.asar` `.vite/build/index.chunk-czypmhn1.js` (`CliSessionDiscovery`), `index.chunk-da82hud4.js`, `index.chunk-kjr3swkg.js` | ClaudeDevKit
- Seen: 2026-12-31 | live, no app restart (the desktop app's process had run since 02:14 that day): the old chat 31f08b56 of a custom compact showed as a second row at 12:28, `archived.json` was written for it at 12:40 local (11:40:11Z), and in the owner's screenshot sent after 13:15 the row was gone; the minutes from the mark to the row going were not seen | Zhratva, a worktree's project folder
- Re-check: right after a custom compact, mark the old chat and count the minutes until its row goes, with no app restart | owner-only
- Status: checked (2026-12-31)
- History: until 2026-12-31 the entry said the mark stops counting once the chat file is written after `at`; a first try with spaces after `:` and `,` did not work, cause not known (by the code not the spaces).

### The desktop app can show a live session twice
- What happens: After a restart of the desktop app a live session showed as two rows. The app joins a chat with its Remote Control row by `bridgeSessionId` of `~/.claude/sessions/<pid>.json` and skips a record whose `updatedAt` is 24 hours old. The mark in `archived.json` (see "The desktop app lists every chat file of the last 48 hours") takes the chat's row away; the Remote Control row stays. Not checked: that the row left still opens the chat.
- Workaround: the `archived.json` mark takes the chat's row away.
- App: desktop app, Remote Control | Claude Code: 2.1.358
- Seen: 2026-12-29 | seen live after an app restart; the join and the 24 hours as reported, not re-read by the keeper (the keeper saw on 2026-12-30 that the session records hold `bridgeSessionId` and `updatedAt`) | ClaudeDevKit
- Re-check: restart the desktop app with a live Remote Control session whose record is older than 24 hours, count its rows and open the one left after the mark | owner-only
- Status: checked (2026-12-29)

### The in-app browser screenshot is at most about 800 px wide
- What happens: The in-app browser (`mcp__Claude_Browser__*`, only in the desktop app) returns a screenshot at most about 800 px wide whatever the window size: 3840x2160 comes back 800x452, 1024 px wide 800 px, a phone window 375 px wide 657 px (its real size). `zoom` only crops the small image.
- Workaround: a headless capture (a design plugin's shot command) renders the page at its real size (full resolution).
- App: desktop app, in-app browser | Claude Code: unknown
- Seen: 2026-11-10 | measured | `browser-checks.md` of a design plugin (the show-idea slot's)
- Re-check: take a screenshot of a wide window in the in-app browser, read its size | owner-only
- Status: checked

### A board sent with `SendUserFile` and `display: render` may not show as a page
- What happens: An HTML board sent with `SendUserFile` and `display: render` is said to open in one click in the built-in browser. A self-contained HTML file (inline styles, `<details>` folds, no scripts) sent with `display: render`, `status: normal` from a background session opened as a page on the computer and on the phone (owner's answer in chat, 2026-12-18). Not stated: which app on the computer he used, and whether the folds were tapped on the phone.
- Workaround: the `design-screen` skill of a design plugin (the show-idea slot's) sends the HTML board itself with `display: render` (the page carries its styles inside) and its screen shots as PNGs; the `scene-sketch` skill of a design plugin (the show-idea slot's) renders the page to a PNG and sends that, the page only on request.
- App: desktop app, phone app | Claude Code: unknown
- Seen: 2026-12-18 | owner's report (yes to "did the sample report open as a page for you and on the phone?") | retro report form, background session; earlier: design-screen skill and scene-sketch skill of design plugins (the show-idea slot's), date and check not stated
- Re-check: send a small HTML file with `display: render` to the desktop app and the phone, tap a `<details>` fold on the phone | owner-only
- Status: checked
- History: before 2026-12-18 `doubtful`: whether the desktop and phone apps show an HTML file as a page was not tested.

### A desktop session can keep waiting for sign-in for Remote Control after the account is signed in
- What happens: A session's `local_*.json` (see "Desktop app data layout") can keep `remoteControlAwaitsSignIn` after the account is signed in (`remote-control-state.json` shows serve on). The session's Remote Control toggle then shows off, and the phone says the computer is unavailable. Seen once: flag set 14:01, cleared 18:41 by the owner's toggle.
- Workaround: turn the session's Remote Control toggle on in the desktop app; it clears the flag.
- App: desktop app, phone app, Remote Control | Claude Code: unknown
- Seen: 2026-12-13 | seen directly (the session's files, the toggle, the phone) | ClaudeDevKit, session «Factorio сервер з'єднання»
- Re-check: when a session's toggle shows off with the account signed in, look for `remoteControlAwaitsSignIn` in its `local_*.json` | owner-only
- Status: checked (2026-12-13)

### Computer use cannot capture or control the Claude desktop app window
- What happens: Computer use cannot capture or control the window of the Claude desktop app: `request_access` for "Claude" is refused.
- Workaround: a PowerShell screen capture: call user32 `SetProcessDPIAware`, then System.Drawing `Graphics.CopyFromScreen` over `SystemInformation.VirtualScreen`, save a PNG and read it. Without the DPI call the capture is cut to the scaled size.
- App: desktop app, computer use, Windows 11 | Claude Code: unknown
- Seen: 2026-12-15 | workaround checked live on Windows 11; the refusal as reported, not re-run by the keeper | project not stated
- Re-check: `request_access` for "Claude" (needs the computer-use tool) | owner-only
- Status: checked (2026-12-15)

### Desktop notifications show the session's name and the start of Claude's reply
- What happens: From 2.1.353 desktop notifications on most claude.ai accounts show the session's name and the start of Claude's reply. "Show previews in local notifications" in `/config` turns that off.
- Workaround: none needed.
- App: Claude Code desktop notifications | Claude Code: 2.1.353
- Seen: 2026-12-19 | official changelog, not seen here | https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md, `docs/claude-news/claude-code-changelog.md`
- Re-check: let a session finish a turn with notifications on and read the notification | owner-only
- Status: checked

### What Markdown and HTML in chat text look like in the desktop app
- What happens: In the dark theme: `#` is a little larger than the body text; `##`, `###` and `####` look like bold text; `#####` and `######` are grey, bold, body size; strikethrough and quote text are grey; a checked task item is grey and struck through. Inline code is a grey chip in a monospace font, `<kbd>` a smaller chip, `<u>` underlines, links are blue. Shown as source text: HTML `span`, `sub`, `sup`, `mark`, `small`, `details`, and `[!NOTE]`. A `diff` code block shows `+` green, `-` red, `!` orange and `#` grey; a comment in a code block is grey; every code block has a frame and a copy button. An emoji circle shows.
- Workaround: none needed.
- App: desktop app, chat text | Claude Code: unknown
- Seen: 2026-12-29 | owner's screenshots, dark theme | ClaudeDevKit, «Discuss: Вигляд тексту в чаті» (`plans/chat-text-look.md`)
- Re-check: send a sample of these forms and look at it in the desktop app | owner-only
- Status: checked (2026-12-29)

### A formula colours chat text in the desktop app, always in a serif font
- What happens: `$\color{orange}{\textsf{...}}$` shows as coloured text. Cyrillic is in a serif font whatever the font command; `\textbf` is bolder. A colour written `#hex` breaks: the source shows as text. Hex without the hash works (`\color{D9A05B}`). Light, middle and dark greys come out the same; dark colours are lightened, so a shade differs from the phone's. `\tiny`, `\small`, `\large`, `\boxed`, `\colorbox` (dimmed), `\fcolorbox` and `\underline` work. `$\color{orange}{\bullet}$` is a small dot of letter height, `\cdot` a tiny one; text after either stays in the normal font.
- Workaround: none for the serif font; grey text in the app's own font comes from the `#####` or `######` heading, strikethrough or a quote (see "What Markdown and HTML in chat text look like in the desktop app").
- App: desktop app, chat text | Claude Code: unknown
- Seen: 2026-12-29 | owner's screenshots, dark theme | ClaudeDevKit, «Discuss: Вигляд тексту в чаті» (`plans/chat-text-look.md`)
- Re-check: send colour formulas, one with `#hex`, and look at them in the desktop app | owner-only
- Status: checked (2026-12-29)

## Phone app

### What Markdown in chat text looks like in the phone app
- What happens: In the dark theme on Android: `#` headings are much larger than in the desktop app; `#####` and `######` are white and bold; quote text is white; inline code is blue; a `#` line in a `diff` block is white, a comment in a Python block grey; `---` shows. Thin italics (`*...*`) is the quietest line plain Markdown gives. So the forms that are grey in the desktop app (see "What Markdown and HTML in chat text look like in the desktop app") are not grey here.
- Workaround: grey text comes from a colour formula (see "A formula colours chat text in the phone app, in the phone's own font").
- App: phone app, Android, chat text | Claude Code: unknown
- Seen: 2026-12-29 | owner's screenshots, dark theme | ClaudeDevKit, «Discuss: Вигляд тексту в чаті» (`plans/chat-text-look.md`)
- Re-check: send a sample of these forms and look at it on the phone | owner-only
- Status: checked (2026-12-29)

### A formula colours chat text in the phone app, in the phone's own font
- What happens: Coloured formula text shows in the phone's own font, not the desktop app's serif: `orange`, `D9A05B`, `7FB58A` (green), `7FA6D9` (blue); hex is written without the hash. A pure grey (`gray`, `808080`) turns white; a tinted one stays grey (`7A8494` the most neutral, `94877A` warmer, `6B7F99` bluish; `5F6875` shows as grey on both apps); `8A8F99` stays bright. Dark colours are lightened, so a shade differs from the desktop's. `\tiny`, `\small` and `\large` do nothing; `\boxed` works. A `~` inside the formula is a space; a Markdown link cannot stand inside it.
- Workaround: for grey text take a tinted grey, such as `5F6875`.
- App: phone app, Android, chat text | Claude Code: unknown
- Seen: 2026-12-29 | owner's screenshots, dark theme | ClaudeDevKit, «Discuss: Вигляд тексту в чаті» (`plans/chat-text-look.md`)
- Re-check: send the grey and colour formulas and look at them on the phone | owner-only
- Status: checked (2026-12-29)

### A one-line formula does not wrap in the phone app
- What happens: A one-line formula such as `$\color{5F6875}{\small\textsf{...}}$` does not wrap. Wider than the text column (about 36-40 characters; 40 wide letters do not fit) it is cut at the edge and gets a horizontal scroll bar. Normal text wraps.
- Workaround: keep a formula line at most 36 characters; put what cannot be that short (a session's name, a link) in normal text.
- App: phone app, Android, chat text | Claude Code: unknown
- Seen: 2026-12-30 | owner's screenshot; the width scaled from his screenshots | ClaudeDevKit, `plans/question-context.md`, "Grey service lines"
- Re-check: send a formula line of 50 characters and look at it on the phone | owner-only
- Status: checked (2026-12-30)
- History: 2026-12-29, a line of about 60 characters was read as seen whole on both screens; the 2026-12-30 screenshot shows it does not hold.

### An image the main session opens with `Read` shows in the owner's phone chat; one a subagent opens does not
- What happens: In the phone app a PNG the session opens with its own `Read` shows in the owner's chat as a picture, unnumbered, next to the set being sent (seen twice on 2026-12-16: once from `Read`, once from `SendUserFile`). A PNG opened with `Read` by a subagent does not show on the phone (tested twice).
- Workaround: a subagent opens the image and reports (see the `design-screen` skill of a design plugin (the show-idea slot's), "Roles").
- App: phone app, Android, Remote Control | Claude Code: unknown
- Seen: 2026-12-16 | controlled live test, the owner answered after each step | ClaudeDevKit, «Discuss: Підписи до картинок»
- Re-check: open a PNG with `Read` in the main session, then in a subagent, in a session the owner watches on the phone | owner-only
- Status: checked (2026-12-16)
- History: 2026-11-20, owner's report, not re-seen (Zhratva): the main session's `Read` of a PNG shows in the phone chat; status `doubtful`. The subagent part is new.

### A longer text between two tool calls of a turn is not stored and reaches no app
- What happens: A longer text the model writes after a tool call and before the next tool call of the same turn is not stored as a text block: the session record holds a `thinking` block whose `signature` (base64) names the type "narration", with an empty text or a short summary. So the text reaches no app. The turn's very first text (no tool call before it) is stored whole, and so is the turn's last text. Short texts between calls are stored: with Opus 5.6 all 8 Ukrainian texts of 56-106 characters were kept and all 16 of 125-244 characters lost, so the border lies between 106 and 125 characters for Ukrainian. English: not measured (records hold English mid-turn texts of up to 188 characters). Sonnet and Haiku: the border is not measured; older records hold narration blocks from Sonnet 5.5 sessions too. In the phone app the summary of such a block may be what shows as one short auto-generated line in place of the text (inferred, see History).
- Workaround: everything the owner must read stands in the turn's last text. A first text of the turn, or a line of at most 90 characters, above a picture is stored, but that does not mean the phone shows it: on 2027-01-01 short stored lines between pictures did not show (one sighting).
- App: all apps (the text is missing from the session record); seen in the phone app over Remote Control | Claude Code: 2.1.358
- Seen: 2027-01-01 | one sighting: session record and owner's screenshot, Android, background session. Text blocks of 76-79 characters, each right before a `SendUserFile` with a caption and `display: render`, were stored whole (not narration); the three pictures showed as one group with a button «Завантажити 3 файли»; over pictures 2 and 3 only the captions showed, not the texts; the screen was cut above picture 1, so whether its text (the turn's first) showed is not known; the turn's last text showed | MyLife, «Discuss: Фільми», session a183e73e
- Seen: 2026-12-30 | controlled test, 3 headless `claude -p --model opus --effort medium` runs, 3 of 3: a first text of 270 characters kept, a 43-character text after a call kept, a 290-character one replaced by a narration block, the last text kept | ClaudeDevKit
- Seen: 2026-12-30 | controlled test, 4 more runs, Ukrainian texts of 56-244 characters, each after a tool call | ClaudeDevKit
- Seen: 2026-12-27 | session records (read again 2026-12-30): 12 pictures had a narration block right before them, their explanations never reached the owner; texts with no call before them did | Job, session 31dad3d8 («Discuss: Технічна співбесіда Google»)
- Seen: 2026-12-27 | owner's screenshot, Android, background session over Remote Control: the full text above a picture showed, then the picture and the last text | Job
- Seen: 2026-12-30 | owner's general remark that text before a picture now seems to show fine on the phone; not a controlled test | ClaudeDevKit
- Re-check: in the record of a session with a longer text between two calls (`~/.claude/projects/<project>/<id>.jsonl`), base64-decode the `signature` of its `thinking` blocks and look for `narration` | safe
- Status: checked (2026-12-30) for what is stored; that a stored short line between pictures may not show on the phone is one sighting (2027-01-01), in line with the 2026-12-16 test in History
- History: until 2026-12-30 two entries, both laid to the phone app. (1) "Text written between tool calls does not show in the phone app chat of a Remote Control session" (controlled test 2026-12-16, «Discuss: Підписи до картинок», the owner answering after each step; owner's report 2026-12-13/14, Zhratva, «Discuss: Відгуки 2026-12-13-2»): no text before or between calls reached the owner, only file cards and the turn's final text. In the 2026-12-16 test a text also appeared and then vanished when the picture came; blank lines or a line with a non-breaking space did not help. The narration blocks do not explain that vanishing (a guess: streamed first, replaced later). (2) "Text before a tool call may show on the phone as one short auto-generated summary line" (owner's screenshot 2026-12-14, one sighting, Job, «Discuss: Технічна співбесіда Google»): that session's record of 2026-12-14 (a12ce66f, 2.1.346) holds a narration block with a summary; the screenshot was not compared with it.

### A `SendUserFile` caption may not show in the phone app
- What happens: On 2027-01-01 (2.1.358, one sighting) the app's own caption showed over pictures 2 and 3 of a group of three: in italic with its square brackets, whole, up to 56 characters, wrapped onto two lines where long (whether the caption of picture 1 showed is not known: the screen was cut). Earlier it did not always show. On 2026-12-27 (2.1.358) the owner's screenshot showed, in order, a grey line «Передано 09.png», the caption in italic and the picture; whether the italic line was the app's own caption or the strip `picture-caption.py` prints on the picture was not checked. Before that, the caption of a `SendUserFile` card did not show at all in the phone app. Tested on 2026-12-16, one PNG each time: a plain caption with no `display`; `display: render`; `display: attach`; `status: proactive`; two sent in parallel; a caption with `<u>` markup. None showed a caption. So the cause is not parallel calls, `display: render` or `<u>`. Earlier sighting the same day (Zhratva): five PNGs sent in parallel, each with `display: "render"`, `status: "normal"` and a two-line caption, showed as large thumbnails with no caption text.
- Workaround: put the meaning of each image into the turn's final text (see "A longer text between two tool calls of a turn is not stored and reaches no app"), or print the caption into the picture itself (a white strip on top): it is part of the picture in every app, but the phone preview may cut both its ends (see "The phone app previews a sent picture as a square cut from its middle"). The second is done by `plugins/agent-kit/hooks/picture-caption.py` (a PreToolUse hook on `SendUserFile` that swaps `files` for a stamped temp copy and refuses a picture with no caption; see "A PreToolUse hook's `updatedInput` also swaps the `files` of a `SendUserFile` call").
- App: phone app, Android, Remote Control, background sessions | Claude Code: 2.1.358 (the screenshots); earlier unknown
- Seen: 2027-01-01 | owner's screenshot and session record (captions `*[...]*`, `display: render`), one sighting | MyLife, «Discuss: Фільми», session a183e73e
- Seen: 2026-12-27 | owner's screenshot, one sighting, the source of the italic line not checked | Job, a background session over Remote Control
- Seen: 2026-12-16 | controlled live test, the owner answered after each step | ClaudeDevKit, «Discuss: Підписи до картинок»
- Seen: 2026-12-16 | owner's screenshot and report, not a controlled test | Zhratva, «Discuss: Картка нового типу страви»
- Re-check: send one PNG with a plain caption with `SendUserFile` to a session the owner watches on the phone; ask whether the caption showed | owner-only
- Status: checked (2027-01-01), one sighting of the caption showing; why none showed on 2026-12-16 is not known
- History: the Zhratva sighting first read "Captions of several images sent in parallel with `SendUserFile` did not show on the phone" with cause unknown (`display: render`, parallel calls or `<u>`), status `doubtful`; the controlled test settled it: captions do not show at all. Status `checked` ("captions do not show") from 2026-12-16 until the 2026-12-27 screenshot, `doubtful` from 2026-12-30 until 2027-01-01.

### The phone app previews a sent picture as a square cut from its middle
- What happens: In the phone app chat the preview of a picture sent with `SendUserFile` is a square cut from the middle of the picture, so the left and right edges of a wide picture are cut off until it is opened.
- Workaround: none checked; open the picture to see all of it.
- App: phone app, Android, Remote Control, background sessions | Claude Code: 2.1.358
- Seen: 2027-01-01 | owner's screenshot: three pictures in one group, each preview a square from the middle, the caption strip printed on the picture cut at both ends | MyLife, «Discuss: Фільми», session a183e73e
- Seen: 2026-12-27 | owner's screenshot | Job, a background session over Remote Control
- Re-check: send a wide picture to a session the owner watches on the phone and look at the preview | owner-only
- Status: checked (2027-01-01)

### A push from a fresh session is refused
- What happens: A `PushNotification` from a fresh session (a `-p` one-shot, a background session, one with Remote Control) was refused with "Not sent - this terminal is active" on 2026-11-20. A push from a session the owner is attached to (PC Service, a live lead) goes through. One observation, 2026-11-24 (2.1.330): a push from the discussion session the owner was talking in (a background `cli` session with Remote Control) arrived; whether it counts as fresh is not known.
- Workaround: a session the owner is attached to (PC Service, a live lead) calls `PushNotification`; the watcher asks a live lead by message first, PC Service only when no lead is live (see `hub.md` of the watcher (the watcher slot's plugin), "Phone push").
- App: phone app, `PushNotification` tool | Claude Code: unknown
- Seen: 2026-11-20 | live test, error text | ClaudeDevKit, `docs/findings/idle-wake-cost.md`; 2026-11-24 | live test, a push from the discussion session the owner was talking in arrived | ClaudeDevKit, the plan push-test-flow (deleted, in commit 4856803)
- Re-check: call `PushNotification` from a throwaway `claude -p` session | owner-only
- Status: checked

### No push shows while the Claude app is open on the phone
- What happens: While the Claude app is open on the phone screen, no push shows. A test push arrived only after the app was closed.
- Workaround: none.
- App: phone app | Claude Code: unknown
- Seen: 2026-11-23 | sighting: a push from a background lead with Remote Control did not show while the owner had the app open | ClaudeDevKit, background lead; 2026-11-20 live test in `docs/findings/idle-wake-cost.md`
- Re-check: send a push with the app open, then closed | owner-only
- Status: checked

### The push tool skips a push while the owner is at the screen
- What happens: `PushNotification` skips a push while the owner is at the screen; the lead's skill treats that as expected. It is not known whether this is the same rule as "Not sent - this terminal is active" (see "A push from a fresh session is refused").
- Workaround: none; a skipped push still counts as sent.
- App: `PushNotification` tool | Claude Code: unknown
- Seen: 2026-11-19 | check not stated | ClaudeDevKit, project-lead skill
- Re-check: call `PushNotification` from an attached session while the owner is at the screen, read the answer | owner-only
- Status: doubtful

### A `PushNotification` answer of "Mobile push requested" does not show the phone got the push
- What happens: The answer "Mobile push requested." only means the request was handed to the server. It is the same answer whether the push reaches the phone or not (live: pushes that arrived and pushes that did not, see "Pushes sent at the same moment collapse into the last one on the phone" and "Some single pushes did not reach the phone, cause unknown").
- Workaround: none; the answer does not prove the phone showed the push.
- App: phone app, `PushNotification` tool | Claude Code: 2.1.330
- Seen: 2026-11-24 | live test, the owner watched the phone with the Claude app closed | ClaudeDevKit, «Обговорення: Як тестувати пуші на телефоні», the plan push-test-flow (deleted, in commit 4856803)
- Re-check: call `PushNotification` from an attached session with the app closed and watch the phone | owner-only
- Status: checked
- History: 2026-11-23, one sighting (a push from a background lead did not show while the app was open), status `doubtful`.

### Pushes sent at the same moment collapse into the last one on the phone
- What happens: Pushes sent at the same moment (parallel tool calls) show on the phone as the last one only: of «4 с», «5 с», «6 с», «7 с» only «7 с» arrived (00:48); of «Тест 8» and «Тест 9» only «9» was seen.
- Workaround: send pushes one after another, about 3-5 s apart: all of them arrive (see the next entry).
- App: phone app, `PushNotification` tool | Claude Code: 2.1.330
- Seen: 2026-11-24 | live test, the owner watched the phone with the Claude app closed | ClaudeDevKit, the plan push-test-flow (deleted, in commit 4856803)
- Re-check: send three pushes in parallel with the app closed, count the arrivals | owner-only
- Status: checked

### Pushes sent one after another about 3-5 s apart all arrive
- What happens: Pushes sent one after another about 3-5 s apart all arrive: «3 с», «6 с», «9 с», «12 с» all arrived (00:51-00:52), the first about 3 s after the owner's «+» (the app was closed right then). So a short delay after the owner leaves the app is not by itself the cause of a lost push.
- Workaround: none needed.
- App: phone app, `PushNotification` tool | Claude Code: 2.1.330
- Seen: 2026-11-24 | live test, the owner watched the phone with the Claude app closed | ClaudeDevKit, the plan push-test-flow (deleted, in commit 4856803)
- Re-check: send four pushes 3 s apart with the app closed, count the arrivals | owner-only
- Status: checked

### Some single pushes did not reach the phone, cause unknown
- What happens: Open, not explained, no rule: single pushes «Тест 4» (2026-11-23 23:47, 5 s after the owner's «+»), three pushes at 20:56 and PC Service's «Тест Pult» (21:08, 14 s after the owner's message in the PC Service chat) did not arrive, while the tool answered "Mobile push requested." Not the delay (see "Pushes sent one after another about 3-5 s apart all arrive") and not a break in 2.1.330: tool pushes arrived on 2.1.330 on 2026-11-24, and the last confirmed tool push before was 2026-11-20 22:27Z from the Pult hub on 2.1.329.
- Workaround: none known.
- App: phone app, `PushNotification` tool | Claude Code: 2.1.330
- Seen: 2026-11-24 | owner's report of pushes that did not arrive, cause not found | ClaudeDevKit, the plan push-test-flow (deleted, in commit 4856803)
- Re-check: send a single push 5 s after the owner leaves the app and watch the phone | owner-only
- Status: doubtful

### The phone app's session list does not group by project or show what waits on the owner
- What happens: The session list of the phone app is not grouped by project and does not show which sessions wait on the owner.
- Workaround: the emergency entry from the phone (PC Service, when a lead is down or the PC has a problem), or the status page of the watcher (the watcher slot's plugin).
- App: phone app | Claude Code: unknown
- Seen: 2026-11-20 | backlog verdict, check not stated | ClaudeDevKit, `BACKLOG.md`
- Re-check: look at the session list on the phone | owner-only
- Status: doubtful

### A background session started without Remote Control does not show in the phone app
- What happens: A background session that has no Remote Control does not show in the phone app; a «Discuss:» session (with it) does. Stated as a consequence of having Remote Control, not tested. Leaving out `--remote-control` does not by itself mean no Remote Control: `remoteControlAtStartup: true` in the user settings gives it to every new session (see "`remoteControlAtStartup: true` gives every new session Remote Control, with or without `--remote-control`"). Since dev-kit 0.1.117 a Manager (task session) starts without the `--settings` no-remote-control file, so it has the link and shows in the app; only the retro and docs background sessions still start without Remote Control.
- Workaround: none.
- App: phone app, Remote Control | Claude Code: unknown
- Seen: date not stated | not tested | `docs/epics/run-all-projects-from-the-phone.md`
- Re-check: start a throwaway background session without the flag, look at the phone | owner-only
- Status: doubtful

### A background task's completion notice can show on the phone as a raw chat entry
- What happens: A background task's completion notice can show in Claude on the phone (Remote Control view) as a raw chat entry that begins «[SYSTEM NOTIFICATION - NOT USER INPUT]», followed by the task id, the tool-use id, the `.output` path and the command. Claude Code itself adds that prefix (no plugin file holds it), so a hook cannot strip it. Seen once: a notice that arrived 1 s after an owner message, while a turn ran, stored in the transcript as an attachment `queued_command` (`commandMode` `task-notification`); the phone input box showed «Поставте в чергу». Not reproduced in a live test with the owner watching the phone: a notice landing mid-turn (also stored as `queued_command`) and one waking an idle session both did NOT show. So a mid-turn notice alone is not the condition; the trigger is unknown. Untested guess: the owner's own message queued at the same moment. Rare.
- Workaround: none; no plugin rule prevents it reliably.
- App: phone app, Remote Control, background Bash commands | Claude Code: 2.1.341
- Seen: 2026-12-11 | transcript read (one sighting) and a live test that did not reproduce it | Zhratva, L: Zhratva, transcript `C--Users-korov-MyRepositories-Zhratva/66f76599-2ea1-4f30-a17e-5ff582dac81a.jsonl` line 350; live test: session 11b515ce-756a-431d-a6b6-b18171afc1a7 (mid-turn notice at line 151, idle wake), ClaudeDevKit
- Re-check: run a short background Bash command in a session the owner watches on the phone, send an owner message a moment before it ends, look for the raw entry | owner-only
- Status: doubtful

### The phone app wraps some code blocks with no language tag; a `console` or `bash` one scrolls sideways
- What happens: In the phone app some code blocks without a language tag wrap long lines, so the end of a long command reads as output. Blocks tagged `bash` or `console` scroll sideways.
- Workaround: give a code block a language tag (`console`).
- App: phone app | Claude Code: unknown
- Seen: 2026-12-18 | the owner's test on the phone | Job, commit 82c3685
- Re-check: send one long line in an untagged block and in a `console` block, look on the phone | owner-only
- Status: checked (2026-12-18)

### A picture sent from the phone to a background session is saved as a file under `~/.claude/uploads`
- What happens: A picture the owner sends from the phone to a background session arrives in the prompt row as an image block, with the text apart. The file is saved as `~/.claude/uploads/<session id>/<8 hex>-image.jpg` and is named in an `inlined_image_paths` attachment of the transcript. Not checked: whether a `UserPromptSubmit` hook's input names it.
- Workaround: none needed; take the file's path from the attachment.
- App: phone app, background sessions | Claude Code: unknown
- Seen: 2026-12-23 and 2026-12-24 | two owner transcripts read | ClaudeDevKit, «M: Пауза після компакту» (`plans/compact-waits-for-owner.md`)
- Seen: 2026-12-25 (2.1.358) | the files are under `~/.claude/uploads`, a transcript holds `inlined_image_paths` | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | a transcript of 2026-12-29 holds the attachment with the path, and the file is there | ClaudeDevKit, retro
- Re-check: read a transcript that holds a phone picture, look for `inlined_image_paths` and the file | safe
- Status: checked (2026-12-30)

## claude.ai and the Console

### The Anthropic API gives no credit balance
- What happens: No Anthropic API endpoint returns the prepaid credit balance. The Admin API has `cost_report` (daily spend in USD; needs an Admin key `sk-ant-admin`, not available to individual Console accounts) and `usage_report/messages` (token usage in 1m, 1h or 1d buckets). So the Console pages (Billing) are the only place to read the balance.
- Workaround: the `balance` command of the paid-api slot's plugin estimates the credit left from the last weekly Console read (credits.md) minus the logged spend since.
- App: Console | Claude Code: unknown
- Seen: 2026-12-04 | docs re-read (the API reference for `get-cost-report` and the usage and cost API guide, platform.claude.com/docs/en/api/admin-api/usage-cost/get-cost-report and /docs/en/api/usage-cost-api) | ClaudeDevKit, API spend log
- Re-check: look for a balance in the API reference and the Console | owner-only
- Status: checked (2026-12-04)

### Claude can connect more than one Google account
- What happens: The official apps changelog announces "Connect multiple Google accounts". Only the title was in the news lines: which apps and connectors it covers is not stated, not tried.
- Workaround: none needed.
- App: claude.ai, connectors | Claude Code: unknown
- Seen: 2026-12-17 | official news, title only | https://claude.com/changelog/connect-multiple-google-accounts, `docs/claude-news/apps-changelog.md`
- Re-check: look at the Google connector settings on claude.ai | owner-only
- Status: checked

### Anthropic announced changes to auto mode and the advisor in Claude Code
- What happens: From February 16, 2027 auto mode requires server-side safety checks and client-side checks stop working: it needs Claude Code 2.1.345 or later, Claude Desktop 19.9903.1 or later (`claude -p` in scripts too), Agent SDK 0.3.345 (TypeScript) or 0.2.192 (Python); a gateway must pass requests and responses through unchanged; a self-hosted runner must drop `CLAUDE_CODE_AUTO_MODE_SERVER=0`. From January 5, 2027 the experimental advisor turns off in Claude Code used through Anthropic's own API and apps; for now an environment variable turns it back on (its name was not read).
- Workaround: none needed (the Claude Code here is 2.1.358).
- App: Claude Code, permission modes | Claude Code: 2.1.358
- Seen: 2026-12-23 | official news, titles only | https://claude.com/changelog/auto-mode-changes-february-16, https://claude.com/changelog/claude-code-advisor-turns-off-by-default, `docs/claude-news/apps-changelog.md`
- Seen: 2026-12-25 (2.1.358) | the two pages read (the advisor page: its description line only), not tried | the same pages
- Seen: 2026-12-30 (2.1.358) | the two pages read, the same dates | ClaudeDevKit, retro
- Re-check: read the two changelog pages | safe
- Status: checked (2026-12-30)

## Remote Control

### `claude remote-control --continue` cannot be combined with `--spawn`
- What happens: `claude remote-control --continue` cannot take `--spawn` (same-dir is the default).
- Workaround: `--continue` is not needed for a spawn server to keep its sessions: a plain re-run of the same `--spawn` command brings them back (see "A `claude remote-control --spawn` server brings back its sessions when started again"). The old line "try `--continue` first; if it fails within 20 s, log CONTINUE-FAILED and start fresh with `--spawn same-dir`" no longer implies that a fresh `--spawn` start loses the session.
- App: Remote Control | Claude Code: unknown
- Seen: date not stated | check not stated; "not yet checked on a real restart" | the watcher's hub rules; 2026-12-11 | the `--spawn` restart test in the entry linked above (the `--continue` combination itself was not re-run) | ClaudeDevKit, discuss-phone-sessions
- Re-check: restart a Remote Control server of a throwaway folder with `--continue` | owner-only
- Status: doubtful

### A `claude remote-control --spawn` server brings back its sessions when started again
- What happens: A server started with `claude remote-control --name 'RC Test' --spawn same-dir --capacity 4`, stopped gracefully with Ctrl-C (`stop-servers.ps1 -TargetPid` of the watcher) and started again with the exact same command in the same folder, brought back its earlier session: same claude.ai session id (session_0118yroFEwZeV22ZuBC1gqNd), same local sessionId (5097a27e-...), output "Capacity: 1/4". Docs (https://code.claude.com/docs/en/remote-control): a plain re-run "brings back every session the server was serving"; it works about four hours after the stop (the same window as `--continue`); not when the server was started with `--no-create-session-in-dir` (its sessions are archived on stop). Past the window (seen once, 2 days after the stop, same command): the server came back with no old session and pre-created a new empty one; when the owner then wrote in the old conversation from the phone, it came back as a child process of the same server with the same claude.ai id (about 11 min after the start). Probable reason, not proven (changelog 2.1.323): a server restarted in the same folder more than 4 hours after it stopped "now keeps its identity for up to 30 days"; `bridge-pointer.json` in the folder's project dir then holds `environmentRevivedAt`. Not checked: a gap over 30 days. Changelog 2.1.348 (not tried): fixed `claude remote-control` reopening an archived session at each start. A spawn server also pre-creates one session in its folder by default (the phone picker shows "1 сесія"). `claude remote-control` in a folder never trusted fails with "Workspace not trusted". A hard kill (`taskkill /T /F`) and a start about 30 s later also brings back the same session (same cse id, 4.5 s after the server; the first start opened its session 3.7 s after the server) and opens no second one. After a real reboot of the PC (server down about 5 minutes) the home folder's server brought back its old conversation and about a second later also opened a new empty session beside it, so the phone listed two: both may come up together (seen once). A fresh pre-created session also has `--resume=<url>` in its command line, so that flag does not tell it from one brought back. The host keeps a copy of a Remote Control talk in `~/.claude/projects/<folder>/<session id>/remote-control/<session id>.jsonl`; for a session nobody wrote in it is 0 bytes and there is no `<session id>.jsonl` directly in the project folder (3 empty sessions looked at). Not checked: a session with real messages after a hard kill, more than one session.
- Workaround: start the server again with the same command (no `--continue`, see "`claude remote-control --continue` cannot be combined with `--spawn`"); after a reboot pc-kit takes the extra empty session off the phone's list (`docs/features/start-leads-at-logon-and-heal-them.md`, "One PC Service in the phone's list").
- App: Remote Control | Claude Code: 2.1.358
- Seen: 2026-12-11 | live test on this PC, ids and the "Capacity: 1/4" output read; docs re-read | ClaudeDevKit, discuss-phone-sessions
- Seen: 2026-12-23 (2.1.357) | the late return, seen once: `servers.log`, `~/.claude/sessions/*.json`, `bridge-pointer.json`; docs re-read | ClaudeDevKit, «Два PC Service»
- Seen: 2026-12-23 | official changelog 2.1.323 and 2.1.348 | https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md, `docs/claude-news/claude-code-changelog.md`
- Seen: 2026-12-30 (2.1.358) | a real reboot of the PC (the two sessions, seen once); live test with a throwaway `--spawn same-dir --capacity 4` server (hard kill and restart); the `remote-control` copies of 3 empty sessions looked at | ClaudeDevKit, `plans/memory-growth-after-start.md` part 4
- Re-check: start a throwaway `claude remote-control --spawn same-dir --capacity 4` server in a trusted folder, stop it with Ctrl-C, start it again with the same command, compare the session ids (starts a server and a session) | owner-only
- Status: checked

### Archiving a served session ends its process; a single-session server ends with it
- What happens: A session served by a `--spawn` server was archived through the API: its child process was gone when looked at minutes later, while the server and its other session kept running. Archiving the only session of a `--continue` server (single session, which the docs say exits when that session ends) ended the server itself within 1-2 s (inferred from timing, not from a log line that names the cause).
- Workaround: none needed.
- App: Remote Control | Claude Code: 2.1.357
- Seen: 2026-12-11 | timing read in transcript e949ce6e and `servers.log` (the `--continue` case) | ClaudeDevKit, «Два PC Service»
- Seen: 2026-12-23 (2.1.357) | live, the processes looked at after the archive (the `--spawn` case) | ClaudeDevKit, «Два PC Service»
- Re-check: archive one session of a throwaway server, look at its processes (starts a server and a session, uses the owner's login token) | owner-only
- Status: checked

### A Remote Control server stops by itself after a long network outage
- What happens: Docs (https://code.claude.com/docs/en/remote-control): when the machine is awake but cannot reach the network, a server gives up after roughly 10 minutes and the `claude remote-control` process exits. Changelog 2.1.325: it exits with status 4 when it stops by itself (single-session runs still exit 0) and 69 when it cannot register. Not tried here.
- Workaround: start the server again (see "A `claude remote-control --spawn` server brings back its sessions when started again").
- App: Remote Control | Claude Code: 2.1.325
- Seen: 2026-12-23 | docs and official changelog, not tried | the docs page above; `docs/claude-news/claude-code-changelog.md`
- Seen: 2026-12-25 (2.1.358) | docs page read again, the same "roughly 10 minutes" line | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | docs page read again, the same line | ClaudeDevKit, retro
- Re-check: read the docs page, "Extended network outage" | safe
- Status: checked (2026-12-30)

### The Remote Control server's own session has a system name
- What happens: The session of a Remote Control server (cwd = the home folder) has a system name like "<user>-e9" in `claude agents --json` (kind `interactive`). The app shows the name the server sets ("PC Service"). `SendMessage` to the name the server sets does not resolve; to the system name it does.
- Workaround: send to the system name from `claude agents --json`; the name the server sets ("PC Service") is the one that shows in the app (see `hub.md` of the watcher (the watcher slot's plugin), "Finding the problem").
- App: Remote Control | Claude Code: 2.1.351
- Seen: 2026-12-17 (CLI 2.1.351) | `claude agents --json` still lists it as "korov-91" | ClaudeDevKit, retro
- Seen: 2026-12-16 (2.1.348) | `claude agents --json` lists it as "korov-91" | ClaudeDevKit, retro
- Seen: 2026-12-13 and 2026-12-15 (2.1.347) | `claude agents --json` lists the home-folder `interactive` session as "korov-84" | ClaudeDevKit, retro
- Seen: 2026-11-23 | live send (the set name failed, the system name worked) and a read of `claude agents --json`; re-check 2026-12-10 (2.1.341): `claude agents --json` lists the home-folder `interactive` session as "korov-ca", not "PC Service" (the suffix changes between server starts; the send was not re-tested) | ClaudeDevKit, PC Service session (then Pult); server started 2026-11-21 with the name Pult
- Seen: 2026-12-18 (2.1.352) | `claude agents --json` still lists it as "korov-91" | ClaudeDevKit, retro
- Seen: 2026-12-19 (2.1.353) | `claude agents --json` lists the home-folder `interactive` session as "korov-e8" (the suffix differs from the earlier ones) | ClaudeDevKit, retro
- Seen: 2026-12-23 (2.1.357) | `claude agents --json` lists two home-folder `interactive` sessions, "korov-0b" and "korov-d2" (both `sdk-cli` with a `bridgeSessionId` in `~/.claude/sessions`); which one is the server's own was not checked | ClaudeDevKit, retro
- Seen: 2026-12-25 (2.1.358) | `claude agents --json` lists one home-folder `interactive` session, "korov-d2" | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | the same, one home-folder `interactive` session, "korov-d2" | ClaudeDevKit, retro
- Re-check: `claude agents --json` | safe
- Status: checked
- History: until 2026-11-23 the entry named only the list; `SendMessage` to the system name was not recorded (status doubtful, date not stated).

### Stopping a Remote Control server: Ctrl-C is graceful, a kill can lock the folder
- What happens: Ctrl-C typed in the console of a `claude remote-control` server is graceful: the server shuts its sessions down and keeps them for the next start. Killing the process can lock the project folder for minutes. Confirmed 2026-12-11: after Ctrl-C by `stop-servers.ps1 -TargetPid` the same command brought back the same session (see "A `claude remote-control --spawn` server brings back its sessions when started again").
- Workaround: send Ctrl-C into the server's console (`stop-servers.ps1` of the watcher injects it).
- App: Remote Control | Claude Code: unknown
- Seen: date not stated | check not stated | the watcher's scripts; 2026-12-11 | live test, graceful stop and restart (the kill-locks-the-folder part not re-tested) | ClaudeDevKit, discuss-phone-sessions
- Re-check: stop a throwaway server with Ctrl-C, then restart it | owner-only
- Status: checked (2026-12-11)
- History: until 2026-12-11 status doubtful (check not stated).

### The «Remote control enabled» push comes with the `--remote-control` flag, not with Remote Control itself
- What happens: A new session started with `--remote-control "<name>"` gives the phone push «Remote control enabled». A new `claude --bg` session started with no `--remote-control` and no `--settings` gets Remote Control from the owner's `remoteControlAtStartup: true` (its job `state.json` has a `bridgeSessionId`), shows in the app, and gives NO push (seen twice, «Тест 3 пушу» and «Тест 5 пушу»; the flag sessions «Тест 4 пушу» and «Тест 6 пушу» pushed, the last started 3 s after «Тест 5»). So the push is tied to the flag, not to the link. `claude --bg --resume <id>` of the same session gives no push, with or without a stored `--remote-control`. `CLAUDE_CLIENT_PRESENCE_FILE` in the environment of `claude --bg` did not stop the push of a flag session.
- Workaround: to have the link without the push, start the session without `--remote-control` (and without a no-remote-control `--settings`): the setting `remoteControlAtStartup: true` gives the link (see the next entry). A session with no link at all: `--settings` holding `{"remoteControlAtStartup":false}` (see the next entry). Wake an existing session with `claude --bg --resume <id>` (no push).
- App: phone app, Remote Control | Claude Code: 2.1.331
- Seen: 2026-11-24 | live test, the owner watched the phone with the Claude app closed and the phone unlocked | ClaudeDevKit, the plan c-session-visibility, "Facts checked live" (deleted, in commit 4856803)
- Re-check: start a throwaway background session with and without `--remote-control "<name>"`, watch the phone | owner-only
- Status: checked
- History: 2026-11-23 (2.1.330, live test, the plan push-noise (deleted, in commit 4856803)): the push was read as coming once when a brand-new session first gets Remote Control, not tied to the flag; replaced on 2026-11-24, when a session with the link and no flag gave no push (why the 2026-11-23 sessions without the flag seemed to push: not identified). 2026-11-20, owner's report, not re-seen: every `--remote-control` launch pushes, and no setting turns it off; the `--settings` no-link file does give no push, because it also gives no link.

### `remoteControlAtStartup: true` gives every new session Remote Control, with or without `--remote-control`
- What happens: With `remoteControlAtStartup: true` in `~/.claude/settings.json`, every new session gets Remote Control, whether or not it is started with `--remote-control`. So a session started without the flag still has Remote Control and shows in the app; it gives no «Remote control enabled» push (the push comes with the flag, see "The «Remote control enabled» push comes with the `--remote-control` flag, not with Remote Control itself").
- Workaround: `claude --bg --settings <path to a JSON file holding {"remoteControlAtStartup": false}> ...` starts a session with no Remote Control; the user's own settings file stays as it is. The file form works like the inline JSON (no `bridgeSessionId` in the job `state.json`; a session with no `--settings` had one) and is the safer form from Windows PowerShell 5.1. Inline from PowerShell 5.1 needs the inner quotes escaped: `--settings '{\"remoteControlAtStartup\":false}'` gave no `bridgeSessionId`, but the job's `respawnFlags` stored the value cut (`remoteControlAtStartup\":false}`). Not tested: whether the plain `'{"remoteControlAtStartup":false}'` fails in PowerShell 5.1 (the quote-cut entry under "Windows shell" suggests it does). `--settings` is kept in the job's `respawnFlags`, so `claude --bg --resume <id>` keeps it: confirmed 2026-11-23 by a resume with `/clear` of a job started with the file (no `bridgeSessionId` after it).
- App: Remote Control, `claude` CLI | Claude Code: unknown
- Seen: 2026-11-23 | live test, the owner watched the phone; later three throwaway `claude --bg` sessions (haiku), each job's `state.json` read | ClaudeDevKit, the plan push-noise (deleted, in commit 4856803)
- Re-check: start a throwaway background session with and without the `--settings` file, look for `bridgeSessionId` in its job `state.json` | owner-only
- Status: checked

### A resume with `/clear` as its prompt clears the context and keeps the job and the Remote Control link
- What happens: `claude --bg --resume <id> -- "/clear"` clears the context: same job (same short id), same `sessionId` in the job's `state.json` (it keeps the OLD id and gains `resumeSessionId` = the new id), same `bridgeSessionId` (the Remote Control link), no phone push. A later question showed the old context gone. The live transcript moves to a NEW `.jsonl` file (`linkScanPath` in the job's `state.json` points at it); `--resume <old id>` still wakes the job. But `claude agents --json --all` lists the job (status idle) with `sessionId` = the NEW id, so the two sources differ. Later sightings: the list may show EITHER id and may flip between them while the session lives (job 92c722d7: the Lead saw the OLD id 92c722d7-... at 2026-11-30 21:34, then the NEW id 54cde1f3-... (about 21:37), then the old id again (2026-12-01 04:38); cause unknown); `state.json` of that job on disk (read 2026-12-02) holds `sessionId` 92c722d7-... and `resumeSessionId` 54cde1f3-.... Both processes (pty host and worker) keep the OLD id in their command line (`--resume ...<old id>.jsonl ... -- /clear`). `claude stop <short id>` stops it at once. `/compact` as the resume prompt works the same way but keeps the same transcript. `/remote-control` as a resume prompt was not retested. A running background shell survives the stop and this resume (see "A background shell outlives `claude stop` and a resume with `/clear`"). Inside the moved session, both the hooks' `session_id` and the env `CLAUDE_CODE_SESSION_ID` of its commands are the NEW id, also after a later stop and resume by the job's first id. The link is not back at once after the clear: a stop in that gap loses it (see "A stop right after a `/clear` resume loses the Remote Control link").
- Workaround: in Git Bash set `MSYS_NO_PATHCONV=1`, or `/clear` becomes a path (from PowerShell it needs nothing). Match a job by its short id or by either id, never by the list's `sessionId` alone (`agent_entries` in `plugins/dev-kit/scripts/sessions.py` does).
- App: Remote Control, background sessions | Claude Code: unknown
- Seen: 2026-11-23 | live test, the owner watched the phone; later a throwaway job without Remote Control, `claude stop` then resume with `/clear`, `state.json` and `claude agents --json --all` compared | ClaudeDevKit, the plan push-noise (deleted, in commit 4856803); 2026-11-30 and 2026-12-01 | the Lead's list readings, `state.json` read 2026-12-02 | ClaudeDevKit, `BACKLOG.md` "False `gone` for a moved Manager after the session list switches ids" (deleted, in commit 533b4c4)
- Seen: 2026-12-17 | a moved background session kept its job id and had a new session id; no live session had the old full id | Job
- Seen: 2026-12-24 (2.1.357) | live test, throwaway haiku `claude --bg` sessions: the hook input's and the env's session id after `/clear` | ClaudeDevKit, «M: Пауза після компакту» (`plans/compact-waits-for-owner.md`)
- Re-check: throwaway background session with Remote Control, `claude stop`, then resume with `/clear`, read its `state.json` and watch the phone | owner-only
- Status: checked

### A stop right after a `/clear` resume loses the Remote Control link
- What happens: After `claude --bg --resume <id> -- /clear` the session shows idle about 0.1 s before it has its Remote Control link again. `claude stop` in that gap (or at the very moment the link appears) drops `bridgeSessionId` from the job's `state.json`; the next resume opens a NEW chat in the Claude app, the owner's pin stays on the old one. Mark in the old transcript: two `bridge-session` lines with an empty `bridgeSessionId` at its end instead of one. Sign that the link is back: `bridgeSessionId` in `~/.claude/sessions/<pid>.json` whose `sessionId` is the new transcript's id. A stop 0.85 s or more after that sign kept the link.
- Workaround: `Wait-LinkBack` in `plugins/pc-kit/scripts/resume-lib.ps1` (waits for that sign, then 2 s).
- App: background sessions, Remote Control, Windows | Claude Code: 2.1.358
- Seen: 2026-12-27 | live test on throwaway haiku `claude --bg` sessions: stops 0-0.5 s after the clear ended lost the link in 4 of 4, stops 1-12 s after kept it in all tries; and the watcher's past moves 2026-12-24..27: the 5 that got a new link all have the double mark, the 31 that kept it have the single one | ClaudeDevKit, «Discuss: Компакт відкриває новий чат»
- Re-check: throwaway background session, resume with `/clear`, stop at once, read `state.json` (starts a session) | owner-only
- Status: checked

### The app's session title is set once, at the first Remote Control connect
- What happens: (Correction 2026-12-18: the app title is not only taken at the first connect: a wake of a stopped session takes a title changed on the server as the session's local name, see "A woken session takes the app's title as its own name". The app title itself stays what PUT set.) The Claude desktop app lists a background session by the title of its Remote Control session on claude.ai (`GET https://api.anthropic.com/v1/code/sessions/<bridgeSessionId from the job's state.json>`, field `response_shape.title`); the desktop app's local files hold no such titles. The title is taken once, when the session first connects. Changing the job's `state.json` `name` and `respawnFlags` and resuming (`claude --bg --resume <id>`) keeps the old title: three leads renamed "P: X" to "L: X" this way still showed "P: X" (the server title of "L: ClaudeDevKit" was 'P: ClaudeDevKit'). `/rename <new>` as the prompt of `claude --bg --resume <id>` changes the local name (`state.json` `name`) but not the app title (that resume of a finished one-shot session made a new job and a new Remote Control session, which got the old title). `PUT https://api.anthropic.com/v1/code/sessions/<bridgeSessionId>` with JSON `{"title": "<new>"}` and the owner's Claude login token (`~/.claude/.credentials.json`, `claudeAiOauth.accessToken`; headers `anthropic-version: 2023-06-01`, `anthropic-beta: ccr-byoc-2025-07-29,oauth-2025-04-20`) returns 200; the title changed and stayed after 1 min with the session running. `PATCH` returns 405. This is the call Claude Code itself makes for a title update (seen in its code). `claude stop` then `claude rm <id>` of a background session archives its Remote Control session (status "archived"), so it leaves the app list (not so after a session Claude already retired, see "A background job retired by Claude and then removed with `claude rm` keeps its Remote Control session active").
  The same holds for the server's own session: `claude remote-control --continue --name "PC Service" ...` reattaches the server's own session created 2026-11-15 (child process `claude.exe --print --sdk-url .../v1/code/sessions/cse_<id> --session-id cse_<id>`, its parent is the server process; that child's `~/.claude/sessions/<pid>.json` holds `bridgeSessionId` session_<id>, name "korov-ca", nameSource derived). Its title stayed "Pult" (the server's first name) although the server ran with `--name "PC Service"`: `--name` does not retitle a continued session. GET works with both the `cse_` and the `session_` form of the id. PUT `{"title":"PC Service"}` on `session_<id>` set the title (read back).
- Workaround: `sync-app-titles.py` of the watcher sets each lead's app title to its name; `start-servers.ps1` runs it. For the server's own session `start-servers.ps1` `Sync-ServerTitle` runs `sync-app-titles.py --bridge <id> <name>`; `resume-lib.ps1` `Get-ServerBridgeId` takes the id kept in `~/.claude/pc-kit/service-session.json` when that session is a live child of the server, else the server's oldest child (a session opened with «+» on the phone is another child of the same server).
- App: desktop app, phone app, Remote Control, background sessions | Claude Code: 2.1.337
- Seen: 2026-11-26 | live test on throwaway sessions | ClaudeDevKit, the plan lead-app-names (deleted, in commit 4856803); 2026-12-05 (2.1.337) | GET and PUT on the server's own session, read back | ClaudeDevKit, M: Назва PC Service на телефоні
- Re-check: start a throwaway background session, rename its job, read the title with GET, set it with PUT, read again (starts a session and uses the owner's login token) | owner-only
- Status: checked

### A title set with PUT shows on the phone at once, without a notification, and names the session's pushes
- What happens: After a `PUT` of a running background session's title on the sessions API (see "The app's session title is set once, at the first Remote Control connect"): (1) the new title shows in the Claude phone app's session list with no manual refresh; (2) with the phone app closed, the title change raised no phone notification; (3) a `PushNotification` sent from that session is titled on the phone with the changed app title, cut at its end (screenshot: «(2) Discuss: Стан у назва...»), not with the local session name; (4) the PUT leaves the local name alone (the job's `state.json` `name`, the transcript's `custom-title`). Not tested: whether renaming a session in the phone app changes the local name.
- Workaround: none needed; to change what a push is titled with, change the app title with PUT.
- App: phone app, Remote Control, background sessions | Claude Code: unknown
- Seen: 2026-12-17 and 2026-12-18 | live tests with the owner on the phone (Android or iPhone not recorded) | ClaudeDevKit, `plans/discuss-session-titles.md` (deleted, in commit 4d0fcfd3)
- Re-check: PUT a new title on a throwaway running session, look at the phone list, send a push from it (a phone push) | owner-only
- Status: checked

### A woken session takes the app's title as its own name
- What happens: When the Remote Control title of a stopped background session was changed on the server (`PUT /v1/code/sessions/<id>`, as our title scripts do), `claude --bg --resume <id> -- "<prompt>"` makes the session take that title as its own name within about 3 s of the wake: the transcript `custom-title`, `state.json` `name` and `respawnFlags` `--name` all change (4 of 4 wakes, with and without `--remote-control` in `respawnFlags`). A change of the title while the session runs does not change the local name (see "A title set with PUT shows on the phone at once, without a notification, and names the session's pushes"). Counter-case, not explained: a lead restarted at 11:51 the same day by `start-servers` while titled "(1) ..." kept its name. `claude respawn` was also seen to leave a marked name (2026-12-25): a lead's job was named "(Z) L: MyPC" (`state.json` `name`, `nameSource` user; transcript `custom-title` the same). A respawn runs no turn, so the `UserPromptSubmit` hook that restores the bare name (`title-count.py`) does not run and the mark stays until the next prompt; the watcher then started a second lead (`~/.claude/pc-kit/logs/servers.log`, 00:34:53-54). Not checked by a controlled test: which step of the respawn makes the takeover.
- Workaround: a `SessionStart` hook (`source: resume`) that sets the app title to the bare name with a PUT (0.4 s) runs before the takeover, so the name stays (2 of 2 wakes, then 3 of 3 with `plugins/dev-kit/hooks/title-count.py`). No marked title may be set for about 15 s after the wake. For a mark left by a respawn: scripts compare names without marks (`session_titles.bare`, `Get-BareName` in pc-kit `resume-lib.ps1`), and a message to such a session is addressed to the name with the mark.
- App: background sessions, Remote Control, desktop app | Claude Code: 2.1.352
- Seen: 2026-12-18 | live tests, throwaway `claude --bg` sessions (haiku), transcript, `state.json` and `respawnFlags` read | ClaudeDevKit, `plans/talk-title-unknown.md`
- Seen: 2026-12-25 (version unknown) | the Lead's report; the session's job `state.json` (job c73dfddf, since removed), transcript and `servers.log`, read only | ClaudeDevKit, task rename-defects
- Re-check: throwaway background session, `claude stop`, PUT a new title, `claude --bg --resume <id> -- "x"`, read `state.json` `name` after 5 s (starts a session and uses the owner's login token) | owner-only
- Status: checked (2026-12-18)

### A background session that is killed and runs again may get a new Remote Control entry
- What happens: A `claude --bg` session whose process is killed (`taskkill /F /T`) and which then runs again may get a NEW Remote Control entry in the app's session list; `bridgeSessionId` in `~/.claude/jobs/<id>/state.json` keeps only the last id. The old entry stays `active` in the list, disconnected (right after the kill it can still show `connected`, see "The sessions API lists the account's sessions, archived ones included"). Not every time: two kills of an idle session started with `--remote-control <name>` and resumed kept the same entry; a session without that flag, killed about every 5 s and resumed, got a new one. The transcript may miss some of the ids (4 entries left on 2026-12-24 04:46-05:08 UTC+1). The cause of the difference was not checked.
- Workaround: `dev-kit-sessions archive --id <short id>` after `claude stop` and before `claude rm`.
- App: background sessions, Remote Control, Windows | Claude Code: 2.1.358
- Seen: 2026-12-24 (2.1.358) | live tests, throwaway `claude --bg` sessions (haiku) | ClaudeDevKit, «M: Прибирання тестових сесій»
- Seen: 2026-12-24 | 4 left entries, 04:46-05:08 UTC+1 | ClaudeDevKit, «M: Перевірки беклогу без тебе»
- Re-check: kill a throwaway background session with `taskkill /F /T`, resume it, list the sessions on the API (starts a session and uses the owner's login token) | owner-only
- Status: checked (2026-12-24)

### The phone's session list keeps a renamed repository's old name
- What happens: After a repository is renamed, the phone app's session list still shows the old name for a session made before: it shows the repository written in the Remote Control session when it was created (`GET /v1/code/sessions/<id>`: `config.sources[0].url`). A custom compact keeps that session, so the old name stays.
- Workaround: give the background job a new link, which keeps its talk and needs no turn: with the session idle, `claude stop <id>`; remove the `bridge*` keys from `~/.claude/jobs/<id>/state.json`; append to its transcript (`linkScanPath`) the line `{"type":"bridge-session","sessionId":"<the transcript's>","bridgeSessionId":"","lastSequenceNum":0}`; `claude respawn <id>`. Removing only the keys of `state.json` is not enough: the old link comes back from the transcript. The old entry goes to the archive, its pin is lost, and a session started with `--remote-control` sends one push (see "The «Remote control enabled» push comes with the `--remote-control` flag, not with Remote Control itself"). Not checked: whether the new chat shows the old messages on the phone.
- App: phone app, Remote Control, background sessions | Claude Code: 2.1.358
- Seen: 2026-12-30 | live on two background jobs (91be21be, 03d01b83); the keeper read their transcripts (an empty `bridge-session` line, a different link later) and `daemon.log` (both respawned); the list itself and the API field as reported | ClaudeDevKit
- Re-check: GET a session made before a rename, read `config.sources[0].url`, compare with the phone list (uses the owner's login token) | owner-only
- Status: checked (2026-12-30)

### The sessions API lists the account's sessions, archived ones included
- What happens: `GET https://api.anthropic.com/v1/code/sessions?limit=100` (no slash before `?`; headers as in "The app's session title is set once, at the first Remote Control connect") lists the account's sessions, newest `updated_at` first, archived ones included: `data[]` with `id`, `title`, `status`, `connection_status` (`connected` / `disconnected`), `created_at`, `updated_at`; the next page is taken by passing `next_cursor` as `cursor`. `connection_status` can lag: after a session's process was killed, its old entry still showed `connected` for about 40 s (one case).
- Workaround: none needed.
- App: Remote Control, sessions API | Claude Code: 2.1.358
- Seen: 2026-12-24 (2.1.358) | live tests, throwaway `claude --bg` sessions (haiku) | ClaudeDevKit, «M: Прибирання тестових сесій»
- Re-check: GET the list with `limit=100` (uses the owner's login token) | owner-only
- Status: checked (2026-12-24)

### A background job retired by Claude and then removed with `claude rm` keeps its Remote Control session active
- What happens: A job that Claude's background service retired by itself (daemon.log `[bg] bg retire <id>: settled, idle 8h`, then `bg settled <id> (done)`) and that the Lead later removed with `claude rm <id>` (answered "removed") kept its Remote Control session status "active", so it stayed in the phone's recent-sessions list (crossed-out folder icon). Two sessions closed the same day by `claude stop` or a kill (daemon.log `bg settled <id> (killed)`) and then `claude rm` got status "archived" and left the list. Case: job 401c9329 "M: Пульт лише для аварій і нові назви" against ee20645b and ea2b4c52. `claude stop <id>` on a running session archives its current Remote Control entry itself (two cases on 2026-12-24: status already "archived" right after the stop, before any `claude rm`). A retired job is not running, so nothing archives its entry (inferred from these cases, not from Claude Code's code). Older entries left by kills are a separate case, see "A background session that is killed and runs again may get a new Remote Control entry".
- Workaround: `POST https://api.anthropic.com/v1/code/sessions/<session_ id>/archive` with body `{}` and the same headers as in "The app's session title is set once, at the first Remote Control connect" returns 200; the status is then "archived" (the call Claude Code's own `archiveRemoteSession` makes, seen in its binary). Read the bridge id before `claude rm` (the job's `state.json` `bridgeSessionId`, or the `session_` id in the transcript); after `claude rm` the job folder is gone.
- App: phone app, Remote Control, background sessions | Claude Code: 2.1.337
- Seen: 2026-12-05 | status read with GET on the three sessions, the archive POST answered 200 and was read back | ClaudeDevKit, M: Назва PC Service на телефоні
- Seen: 2026-12-24 (2.1.358) | live tests, throwaway `claude --bg` sessions (haiku): `claude stop` on a running session, status read right after (two cases) | ClaudeDevKit, «M: Прибирання тестових сесій»
- Re-check: retire or stop a throwaway job, `claude rm` it, read the status with GET (starts a session and uses the owner's login token) | owner-only
- Status: checked
- History: until 2026-12-24 the entry read that `claude rm` archives the Remote Control session only when it stops a job that has not settled yet (inferred on 2026-12-05).

### A message a Remote Control server session schedules into itself with `send_later` arrives as plain text, not as a command
- What happens: In a Remote Control server session (PC Service, the child of `claude remote-control`), a message the session schedules into itself with the tool `mcp__claude-code-remote__send_later` arrives as a plain message from the routine (trigger), not as a typed command. `/clear` sent this way at 12:20 and `/continue-work-in-another-context load <file>` at 12:21 did not run: the context was not cleared and the skill did not run. The same two lines typed from the phone do run as commands (the plan pc-service-idle-move (deleted, in commit 444c8940), 2026-12-11). Not tested, from Claude Code's binary strings only: sending a user event to a session through the cloud API (`sendEventToRemoteSession`, POST .../events) is refused unsigned by a session bound to this machine ("Refused unsigned by a session bound to this machine; resending signed").
- Workaround: none found for the command; PC Service is not moved: its server starts with `CLAUDE_CODE_AUTO_COMPACT_WINDOW=200000` (`$HubCompactWindow` in `start-servers.ps1`, since 2026-12-18; 100000 before, which made it thrash, see "`CLAUDE_CODE_AUTO_COMPACT_WINDOW` counts the whole context, and a window near the starting size makes autocompact thrash"), so Claude Code's built-in auto compact keeps it short (since 2026-12-13; see "`CLAUDE_CODE_AUTO_COMPACT_WINDOW` in the environment wins over `modelSettings.<model>.autoCompactWindow`").
- App: Remote Control | Claude Code: 2.1.346 (the version on 2026-12-13, when this entry was written; not read inside the failed session)
- Seen: 2026-12-13 | live test (the two lines did not run); the `sendEventToRemoteSession` text from the binary, not tested | ClaudeDevKit, the plan pc-service-idle-move (deleted, in commit 444c8940) "Live test failed"
- Re-check: in a throwaway Remote Control server, `send_later` "/clear" in 1 min, then ask for a word said before (starts a server and a session) | owner-only
- Status: checked
- History: until 2026-12-14 the Workaround read "PC Service's idle move is off (the watcher's release 0.1.78)"; the stopgap was 0.1.79.

### A Remote Control server's spawned session inherits the server's environment, with three exceptions
- What happens: The session a `claude remote-control` server spawns (`claude --print --sdk-url ...`) inherits the environment of the server process, except `CLAUDE_CODE_BRIDGE_SESSION_ID`, `CLAUDE_CODE_SESSION_ATTENDED` and `CLAUDE_CODE_SESSION_ID` (read from the process environment block, the PEB). Its command line has no `--settings`.
- Workaround: set an env variable for the server's session in the server's own environment (`start-servers.ps1` does so for `CLAUDE_CODE_AUTO_COMPACT_WINDOW`); `--settings` cannot be passed to it.
- App: Remote Control | Claude Code: 2.1.346
- Seen: 2026-12-14 | live test, the spawned process's environment and command line read | ClaudeDevKit, the plan pc-service-idle-move (deleted, in commit 444c8940) "Route search 2"
- Re-check: start a throwaway server with a marked env variable, read its spawned child's environment (starts a server and a session) | owner-only
- Status: checked

### `CLAUDE_CODE_AUTO_COMPACT_WINDOW` counts the whole context, and a window near the starting size makes autocompact thrash
- What happens: The window counts the whole context, the starting part included (system prompt, tool definitions, lists of skills and agents, hook text). When the start nearly fills it, Claude Code compacts again at once; after three compactions in a row within 3 turns of each other it ends the turn with the synthetic error "Autocompact is thrashing..." (`apiError: autocompact_thrashing`, `isApiErrorMessage: true`). Case: window 100000, context 87-99 thousand right after each compact, the third compact at preTokens 89826.
- Workaround: set the window well above the measured start (PC Service: 200000).
- App: Remote Control server session | Claude Code: 2.1.352
- Seen: 2026-12-18 | transcript read (lines 1260-1397), error text | `remote-control` server session (PC Service), transcript C:/Users/korov/.claude/projects/C--Users-korov/7966c247-5da3-505e-9f88-279448e31671.jsonl
- Re-check: none cheap (needs a long session with a small window) | owner-only
- Status: checked

### Claude Code 2.1.354 fixed several Remote Control faults
- What happens: Per the changelog, 2.1.354 fixed: a failed start deleting a returning session's worktree and unpushed commits; files sent from sessions served by `claude remote-control` not opening in the Claude phone apps; sessions looking idle in the Claude apps after an API error or usage limit; some sessions ending for good when opened after the computer slept for hours.
- Workaround: none needed.
- App: Remote Control, phone app | Claude Code: 2.1.354
- Seen: 2026-12-23 | official changelog, not tried | https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md, `docs/claude-news/claude-code-changelog.md`
- Re-check: none cheap | owner-only
- Status: checked (2026-12-23)

## Background sessions

### `claude --bg` with `bypassPermissions` fails until the owner accepts a disclaimer once
- What happens: `claude --bg --permission-mode bypassPermissions` fails with exit 1 until the owner accepts a disclaimer once per machine. The accepted choice is recorded as `skipDangerousModePermissionPrompt` in the user settings.
- Workaround: the owner runs `claude --dangerously-skip-permissions` interactively once and accepts.
- App: background sessions | Claude Code: 2.1.351
- Seen: 2026-11-15 | live, exit code; re-check 2026-12-10 (2.1.341), 2026-12-13 (2.1.346), 2026-12-15 (2.1.347), 2026-12-16 (2.1.348) and 2026-12-17 (2.1.351): `skipDangerousModePermissionPrompt` is present in `~/.claude/settings.json` | ClaudeDevKit, project-lead skill
- Seen: 2026-12-18 (2.1.352) | `skipDangerousModePermissionPrompt` still present | ClaudeDevKit, retro
- Seen: 2026-12-19 (2.1.353) | `skipDangerousModePermissionPrompt` still present | ClaudeDevKit, retro
- Seen: 2026-12-23 (2.1.357) | `skipDangerousModePermissionPrompt` still present | ClaudeDevKit, retro
- Seen: 2026-12-25 (2.1.358) | `skipDangerousModePermissionPrompt` still present | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | `skipDangerousModePermissionPrompt` still present | ClaudeDevKit, retro
- Re-check: look for `skipDangerousModePermissionPrompt` in `~/.claude/settings.json` | safe
- Status: checked

### After the disclaimer, a background session in `bypassPermissions` runs commands with no prompt
- What happens: After the owner accepted the disclaimer, a background session in `bypassPermissions` ran a shell command with no prompt.
  Exception: a recognized dangerous `rm` still asks (see "An rm with a variable path asks for permission even in bypassPermissions").
- Workaround: none needed.
- App: background sessions | Claude Code: unknown
- Seen: 2026-11-15 | live test | ClaudeDevKit, project-lead skill
- Re-check: start a throwaway background session, ask it to run `echo hi` | owner-only
- Status: checked

### An rm with a variable path asks for permission even in bypassPermissions
- What happens: Claude Code does not auto-approve a recognized rm/rmdir critical-path removal in any mode. Which commands are held (live, 2026-12-18, 2.1.352, headless `-p` runs in `bypassPermissions`, one command per run):
  Held, recursive or not, `rm` and `rmdir`: a target of two variables joined by a slash whose values the check cannot resolve (`b` a loop variable): `rm $J/$b`, `rm -f "$J/$b"`, `"${J}/${b}"`, `"$J"/"$b"`, `$J/$b.txt`, `$J/$b/$b`, `"$J/$(basename $b)"`, `rmdir $J/$b`, `rm -rf "$J/$b"`, `rm -f "$J//$b"`. Inside `bash -c '...'` it is held when the loop and the rm both stand inside the quotes; `export J=.. b=..; bash -c 'rm -f $J/$b'` and `eval 'rm -f $J/$b'` in a loop were not held, nor was `ssh <host> "rm -f $J/$b"`, nor `claude --version -p 'Run: ... rm -rf $J/$b ...'`.
  Not held: the same `$J/$b` when both are assigned literals in the same command outside a loop; one variable alone, recursive or not (`rm "$f"`, `rm -rf "$f"`, `rmdir "$d"`, from env, a loop or mktemp); `"$J/x.txt"`, `$J/sub/$b`, `$J/x$b`, `$J$b`; `"$(pwd)/$b"`, `"${J%/}/$b"`, `"${J:-x}/$b"`; `"${J:?}"/"${b:?}"`, the form the error text itself names.
  Glob: `rm -f shots/*` alone ran; after `cd <dir> && echo hi;` it was held ("can't follow the directory changes"); `cd shots && rm -rf ./*` was held (workspace directory); `rm $T/*.png` with `T` a literal in the same command ran. `rm -rf /<name>` (a child of root) was held.
  Text only, not held: such an rm in a heredoc body written to a file (quoted or open delimiter) or fed to python, in a `grep` pattern, an `echo` string, an argument of `claude --version '...'`. A heredoc fed to `bash` is not held either, though it runs. (On 2.1.336 a quoted `claude -p` prompt was held; not re-run as a real `claude -p` prompt.)
  Not checked in a background session (there the hold is a prompt; in `-p` it is an instant error).
  Docs (https://code.claude.com/docs/en/permission-modes, "Actions no mode auto-approves"): "Claude Code doesn't auto-approve the following in any mode, including `bypassPermissions`": such removals, "which no allow rule or PreToolUse hook "allow" approves, and Bash commands flagged `Dangerous rm operation not ruled out`". Critical paths: root, a direct child of root, home, drive roots, the working directory and its parents; a target starting with a variable counts (an empty variable can make `$J/$b` a child of root). Deny rules and a PreToolUse hook deny still work in every mode. In a background session the prompt has no one to answer: the session shows waitingFor "permission prompt", and after about 2 minutes (16:08:43Z -> 16:10:44Z) the tool result is an error: "Permission for this command was denied by a built-in Claude Code safety check, not by the user... (the permission prompt timed out, or none was shown). The command was NOT run" ... "Dangerous rm operation detected". The same denial came for an rm text only inside a single-quoted `claude -p` prompt; the denial says such an rm "is parsed again before it runs (it is inside a quoted string or after eval), so a pasted guard's quotes would not protect it."
  How long the prompt stands (one case of each on 2.1.358): in a background session's main turn it still times out after 2 minutes (`permissionDecision.reasonType: safetyCheck`, `toolResultRemedy.removal_risk: unread_command`). The prompt of a subagent of a background session did not time out: it stood 8 h 11 min until the owner allowed it on the phone. In a second case a subagent's prompt for a held Bash command still stood after 185 s, when the session was stopped. What the session shows meanwhile: "A standing permission prompt shows in `claude agents --json` and the session's state files". Another command held for the same dangerous-rm check: see "A heredoc body with `$$(` beside an rm is held for permission".
- Workaround: write a literal absolute path, or delete in Python (`shutil.rmtree` on a checked path); the hook `plugins/agent-kit/hooks/variable-rm.py` (dev-kit 0.1.175, in agent-kit since 0.1.0) refuses such commands at once.
- App: background sessions, subagents | Claude Code: 2.1.358
- Seen: 2026-12-04 | live (error text, waitingFor state) | Zhratva, transcript f741c8aa (bg, bypassPermissions, `for b in ...; do rm -rf $J/$b; ...; done` with J a literal job tmp path); ClaudeDevKit, transcript 53b79ca6 (bg, bypassPermissions, rm text inside a quoted `claude -p` prompt)
- Seen: 2026-12-18 (2.1.352) | live headless runs `claude -p --model haiku --setting-sources project --permission-mode bypassPermissions` in a throwaway folder, none of our hooks, one command per run, judged by the tool result and by which files were gone | ClaudeDevKit, task host-checks
- Seen: 2026-12-25 | official changelog 2.1.358, not tried: on Windows, auto mode now checks an `rm` in Git Bash whose target is not written out (`cd out && rm -rf *`) instead of asking or refusing; it names auto mode only, `bypassPermissions` is not mentioned | https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md, `docs/claude-news/claude-code-changelog.md`
- Seen: 2026-12-31 (2.1.358) | transcript read, the 2-minute timeout in a main turn: call 10:22:55Z, denied 10:24:56Z | ClaudeDevKit, task held-command, transcript 76758f9d
- Seen: 2026-12-31 (2.1.358) | transcript read, the subagent's prompt: 02:05:39Z to 10:16:59Z, allowed by the owner on the phone | ClaudeDevKit, task held-command, session 8fff4eb6-86eb-4184-b20a-24d489681f84, `subagents/agent-a558d475f0d81c10e.jsonl`
- Seen: 2026-12-31 (2.1.358) | live: a throwaway `claude --bg` haiku session with no Remote Control, `bypassPermissions`, the subagent's prompt stood 185 s until the session was stopped | ClaudeDevKit, task held-command
- Re-check: a headless `claude -p --model haiku --setting-sources project --permission-mode bypassPermissions` run in a throwaway folder with `rm $J/$b` in a loop shows the hold as an instant error (starts a session; not in a background session: there it holds a prompt) | owner-only
- Status: checked (2026-12-31)
- History: until 2026-12-18 the What happens line said any "variable path" was held and the Re-check was owner-only; the 2026-12-18 runs show that one variable alone is not held, only two variables joined by a slash (and a glob after a `cd`).

### A heredoc body with `$$(` beside an rm is held for permission
- What happens: A Bash command with a quoted heredoc (`<<'EOF'`) whose body holds `$$(`, `$${` or `$$[` (typical: JavaScript `$$('.x')`; also after a backslash) and that has an `rm` of any literal path outside the body is held in every mode, `bypassPermissions` included: "This command could not be checked for dangerous rm operations: the shell may read it differently than it was parsed." With no `rm` but with a quoted `sed 's|a|b|g'` before the heredoc it was held too ("Claude Code can't be sure it read this command the way the shell will"). With neither such an `rm` nor such a `sed` the same body ran.
  Not held beside an `rm`: `$$` before a letter, a quote, a space, a backtick or the end; `$(x)`, `${x}`, `$((1))`, `$[1]`, `$'x'`, backticks, an unclosed `$(`, `${` or backtick, a backslash at line end, unbalanced quotes; 20 groups of real past heredoc bodies (about 13000 characters each) without the sign. The size does not matter.
  How long such a prompt stands in a background session: see "An rm with a variable path asks for permission even in bypassPermissions".
- Workaround: agent-kit's `windows-traps.py` hook (0.2.88) moves such a body to a file in `bypassPermissions` sessions; else write the file with the Write tool.
- App: Bash tool, permission modes | Claude Code: 2.1.358
- Seen: 2026-12-31 (2.1.358) | live headless runs `claude -p --model haiku --setting-sources project --permission-mode bypassPermissions`, a PreToolUse hook swapping the command in, one command per run, Windows | ClaudeDevKit, task held-command (`plans/held-command.md` (deleted, in commit fd85f29e))
- Re-check: a headless run as above with a quoted heredoc holding `$$('.x')` and an `rm` of a literal path outside it (starts a session) | owner-only
- Status: checked (2026-12-31)

### A standing permission prompt shows in `claude agents --json` and the session's state files
- What happens: while a background session's permission prompt for a Bash command stands:
  - `claude agents --json` gives the session `status: waiting`, `state: blocked`, `waitingFor: permission prompt`;
  - `~/.claude/sessions/<pid>.json` gives the same `status` and `waitingFor`, with `statusUpdatedAt` = when the prompt came (it did not move for 3 minutes);
  - `~/.claude/jobs/<id>/state.json` gives `needs: approve Bash: <command>`, `tempo: blocked`, and `inFlight.tasks: 1` with kind `local_agent` (the prompt was a subagent's).
  The same fields came for a prompt of the session's own turn (looked at for its first minute). How long the prompt stands: see "An rm with a variable path asks for permission even in bypassPermissions".
- Workaround: none needed; `plugins/dev-kit/scripts/held_prompt.py` uses these fields.
- App: background sessions, subagents | Claude Code: 2.1.358
- Seen: 2026-12-31 (2.1.358) | live: two throwaway `claude --bg` sessions, one a haiku session with no Remote Control in `bypassPermissions` whose subagent sent the held command (watched 3 minutes), one with the prompt in its own turn | ClaudeDevKit, task held-command
- Re-check: while a background session waits on a permission prompt, read `claude agents --json`, its `sessions/<pid>.json` and `jobs/<id>/state.json` (needs a new session to make a prompt) | owner-only
- Status: checked (2026-12-31)

### `--add-dir <path> -- "<prompt>"` swallows the prompt as a path
- What happens: The `--add-dir` flag takes several values, so `--add-dir <path> -- "<prompt>"` reads the prompt as one more path, and the session starts idle with no prompt.
- Workaround: always write `--add-dir=<path>`.
- App: background sessions, `claude` CLI | Claude Code: unknown
- Seen: 2026-11-15 | live | Zhratva
- Re-check: start a throwaway session both ways and see whether it works on the prompt | owner-only
- Status: checked

### `claude -w` cuts the worktree from the remote's default branch
- What happens: `claude -w` cuts the new worktree from the remote's default branch, not from the local main, so it can be far behind (seen: 6 weeks old, without `.claude/dev-kit.md`).
- Workaround: create the worktree by hand with `git worktree add`.
- App: `claude` CLI | Claude Code: unknown
- Seen: date not stated | seen live | project-lead skill
- Re-check: `claude -w` in a throwaway repo whose local main is ahead of the remote | owner-only
- Status: checked

### `claude --bg` prints only a short id
- What happens: `claude --bg` prints only the 8-hex short id. An id pasted from its output may carry a CR or spaces and then matches nothing.
- Workaround: trim the id before use (`plugins/dev-kit/scripts/sessions.py` does).
- App: background sessions | Claude Code: unknown
- Seen: date not stated | check not stated | project-lead skill, `sessions.py`
- Re-check: `claude --bg` a throwaway session, read the output bytes | owner-only
- Status: doubtful

### "Workspace not trusted" blocks a background session in a new folder
- What happens: A background session in a folder never opened with `claude` stops with "Workspace not trusted". `claude remote-control` in such a folder fails with the same text (seen 2026-12-11, ClaudeDevKit, discuss-phone-sessions). The full text of `claude --bg` in a never-opened git folder: "Workspace not trusted. Run `claude` in <path> once and accept the trust prompt, then retry.". The trust is stored in `~/.claude.json` as `projects["<path with />"].hasTrustDialogAccepted: true`; with it written there, the same command started the session. A trusted parent folder does not cover a nested git repository (changelog). The docs say trust is keyed on the repository root, and in a worktree on the main checkout's root (read through a summary, not tried). `~/.claude.json` is saved under a lock folder `~/.claude.json.lock`; with that folder left there, `claude mcp add` waited about 10 s, took it over and saved.
- Workaround: for a folder the owner named, `start-session.ps1 -TrustFolder` of the watcher slot's plugin; else the owner runs `claude` once in that folder and accepts the prompt.
- App: background sessions, Remote Control, `claude` CLI | Claude Code: 2.1.357
- Seen: date not stated | error text | project-lead skill; 2026-12-04 | refusal of a test folder under `~/.claude/jobs` as a session folder | ClaudeDevKit, plan mailbox
- Seen: 2026-12-23 (2.1.357) | live test in a throwaway home (`USERPROFILE` set to a temp folder, no login): the error text, the key, the lock folder | ClaudeDevKit, task session «Два PC Service»
- Seen: 2026-12-23 | official changelog, names the same key and "Fixed nested git repositories inheriting trust from a parent directory" | `docs/claude-news/claude-code-changelog.md` (about lines 996 and 8691)
- Seen: 2026-12-23 | docs, read through a summary | https://code.claude.com/docs/en/permissions
- Re-check: in a throwaway `USERPROFILE`, `claude --bg` in a never-opened git folder, then write the key and run it again (starts a session) | owner-only
- Status: checked

### `claude --bg --resume <id>` with any other flag starts a copy
- What happens: `claude --bg --resume <sessionId>` with no other flag wakes the session under the same id with its saved options (name, Remote Control, model, permission mode). Any other flag makes claude start a copy instead.
- Workaround: set model, effort and mode in the job's saved options (`~/.claude/jobs/<short id>/state.json`, "respawnFlags") before the resume; add no flag.
- App: background sessions | Claude Code: unknown
- Seen: date not stated | check not stated | the watcher's hub rules, `resume-lib.ps1` of the watcher
- Re-check: throwaway session, `claude stop`, then `claude --bg --resume <id> -- 'x'` | owner-only
- Status: doubtful

### A just-stopped session keeps its processes for about 1 s
- What happens: A stopped session keeps its processes about 1 s after `claude agents` drops its pid (2026-12-18, 2.1.352: still about 2 s after `claude stop`). A `claude --bg --resume` in that gap says "already running" and starts a copy without the saved flags (default model and mode): 2 copies in 3 resumes right after the pid left the list. The same holds for a session that still runs: `claude --bg --resume <id> -- "<prompt>"` on it starts a copy under a new id without the saved options (live test 2026-12-18, ClaudeDevKit, `plans/talk-title-unknown.md`); wait until its process entry in `~/.claude/sessions` is gone. The same happens when the background service has already brought a session back before the `claude --bg --resume <id>`: the resume starts a copy with a new job id and a title of its own (seen: "started a copy as 3c0603b7", its name became "bash foreground sleep test").
- Workaround: wait until the session's processes are gone (up to 60 s); if a copy appears ("started a copy as <id>"), `claude stop` and `claude rm` it (`rm` works only after it exited) and retry once.
- App: background sessions | Claude Code: 2.1.358
- Seen: 2026-11-19 | live test | ClaudeDevKit, watcher resume
- Seen: 2026-12-24 (2.1.358) | live test, throwaway `claude --bg` sessions (haiku): resume of a session the service had brought back | ClaudeDevKit, «M: Прибирання тестових сесій»
- Seen: 2026-12-30 (2.1.358) | live test, throwaway haiku background session 44557880, idle, state `done`: `claude stop` called at 23:11:50.714 local, returned at 51.339; `claude agents --json --all` showed no pid already at 50.73-50.87, state still `done` (not `stopped` in about 5 s of polling, nor in the job's `state.json` some minutes later); `daemon.log` wrote `bg settled 44557880 (killed)` at 22:11:52.448Z, about 1.7 s after the pid left the list. So right after the pid goes, the job's last log line is still the old `bg spawned`: it does not mean the session was closed long ago | ClaudeDevKit, plan memory-growth-after-start
- Re-check: throwaway session, `claude stop`, resume at once | owner-only
- Status: checked

### Claude closes an idle background session after 8 h of waiting, 1 h without Remote Control
- What happens: Claude's background service closes (retires) an unpinned background session that waits for input for 8 h, and for 1 h without Remote Control. The close shows in `~/.claude/daemon.log` as `[bg] bg retire <id>` (with `idle-prompt`) and `bg spawned <id>`. A plain `claude stop` writes no retire line. Whether a Manager started without `--remote-control` is closed after 1 h is not settled: one place names only 8 h.
- Workaround: pin a lead; a closed session is brought back with `claude respawn <id>`.
- App: background sessions | Claude Code: unknown
- Seen: date not stated | read of daemon.log, rule not tested | the watcher's scripts, the watcher's hub rules; 2026-12-10 (2.1.341) | daemon.log: many unpinned `bg retire <id>: ... idle 8h` lines (also `settled`, not only `idle-prompt`); no 1 h close without a low-memory mark was found, so the 1 h part stays unconfirmed; 2026-12-13 (2.1.346) | daemon.log: `idle 8h` retire lines up to 2026-12-12, still no 1 h close; 2026-12-15 (daemon 2.1.347) | daemon.log: `idle 8h` lines up to 2026-12-15; the only two `idle 60m` lines (2026-12-14) are `settled` closes of `(shell)` jobs, not of a session waiting for input; 2026-12-16 (2.1.348) | daemon.log: `idle 8h` lines up to 2026-12-16 (9692704f, `idle-prompt`), no new `idle 60m` line; 2026-12-17 (2.1.351) | daemon.log: the latest `idle 8h` line is still 2026-12-16, no new `idle 60m` line | ClaudeDevKit, retro
- Seen: 2026-12-18 (2.1.352) | daemon.log: latest `idle 8h` line 2026-12-16; `idle 60m` lines are `settled` closes (also 2026-12-18 00:13Z, 7bbd317d), still no 1 h close seen of a session waiting for input | ClaudeDevKit, retro
- Seen: 2026-12-19 (2.1.353) | daemon.log: latest `idle 8h` line 2026-12-16; the latest `idle 60m` lines are `settled` closes, still no 1 h close seen of a session waiting for input | ClaudeDevKit, retro
- Seen: 2026-12-23 (2.1.357) | daemon.log: latest `idle 8h` line 2026-12-16, latest `idle 60m` line 2026-12-18 (`settled`); the 1 h part stays unconfirmed | ClaudeDevKit, retro
- Seen: 2026-12-25 (2.1.358) | daemon.log: new `idle 8h` retire lines on 2026-12-24 (29ca2aad `idle-prompt`); the latest `idle 60m` without a low-memory mark is still 2026-12-18 (`settled`) | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | daemon.log: a new `idle 8h` line on 2026-12-27 (91be21be, `settled`); the latest `idle 60m` without a low-memory mark is still 2026-12-18 | ClaudeDevKit, retro
- Re-check: `tail -n 200 ~/.claude/daemon.log | grep 'bg retire'` | safe
- Status: doubtful

### A low-memory spell closes idle background sessions
- What happens: On low memory Claude Code closes idle background sessions early. On 2026-11-16 a Manager that waited on the owner vanished; a stopped background watcher of a lead was seen in the same spell. A long low-memory spell can close pinned sessions too (see "Pinned sessions are not closed when idle"), also one respawned a minute before. A background shell command is stopped by a separate rule (see "Claude Code stops an idle background shell command under OS memory pressure (Windows too)"). The free memory logged at such spells was 372-851 MB (`bg: low memory (<N>MB free)`). The changelog says background sessions waiting on a scheduled wakeup (`/loop`) are left running through low memory (not tested).
- Workaround: bring the session back with `claude respawn <id>`; the watcher heals leads, and also brings back the registered task sessions, the sessions started with `start-session.ps1` (its `Invoke-TaskHeal`) and the sessions of a project's `## schedule` section; it brings back in one round all that fit while 1536 MB of memory stay free after them (one per round only when its memory script gives no answer). No documented setting turns the close off or changes its limit (2026-12-24: web search of the official docs, `docs/claude-news/claude-code-changelog.md` and the strings of claude.exe 2.1.358 showed none). A public bug report (https://github.com/anthropics/claude-code/issues/108100, about 2.1.319 on Windows) names an internal flag `tengu_bg_low_mem_mb`, default 1024 MB of free memory: reported, not verified by us (seen only in a search summary).
- App: background sessions | Claude Code: 2.1.358
- Seen: 2026-11-16 | seen live; re-check 2026-12-10 (2.1.341): `daemon.log` holds lines like `bg retire e173b177: idle-prompt, idle 5m [low memory, pinned]` (2026-12-10 18:54Z; pinned sessions were closed too); re-check 2026-12-15: more `idle-prompt ... [low memory]` lines on 2026-12-13 22:42Z; re-check 2026-12-16 (2.1.348): those lines are still the latest `low memory` ones; the same on 2026-12-17 (2.1.351) | ClaudeDevKit, watcher
- Seen: 2026-12-18 (2.1.352) | the latest `low memory` lines are still those of 2026-12-13 | ClaudeDevKit, retro
- Seen: 2026-12-19 (2.1.353) | the latest `low memory` lines are still those of 2026-12-13 | ClaudeDevKit, retro
- Seen: 2026-12-23 (2.1.357) | new `bg retire ... [low memory, pinned]` lines on 2026-12-20 21:07Z and 2026-12-21 10:36Z (idle 3h to 13h, pinned ones too) | ClaudeDevKit, retro
- Seen: 2026-12-24 | `daemon.log`, read: `bg: low memory (691MB free)` at 02:25:19Z, then `bg spawned 29ca2aad (fleet)`, and at 02:26:42Z `bg retire 29ca2aad: idle-prompt, idle 1m [low memory, pinned]` | ClaudeDevKit, `plans/pin-started-sessions.md` (deleted, in commit cb6ab03b)
- Seen: 2026-12-24 (2.1.358) | `daemon.log`, read: at 13:40:50Z `bg: low memory persists after shedding non-pinned - retiring pinned settled workers as a last resort`, then six pinned idle sessions retired, among them `bg retire 29ca2aad: idle-prompt, idle 13m [low memory, pinned]` | ClaudeDevKit, «M: Ідеї не гаснуть»
- Seen: 2026-12-24 | changelog read (`docs/claude-news/claude-code-changelog.md`, section 2.1.290, grep "scheduled wakeup"): "Changed background sessions waiting on a scheduled wakeup (`/loop`): they are now left running through updates and low memory" | ClaudeDevKit, «M: Ідеї не гаснуть»
- Seen: 2026-12-25 (2.1.358) | `daemon.log`: more `[low memory, pinned]` retire lines on 2026-12-24 15:52-15:55Z | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | `daemon.log`: `bg: low memory (932MB free)` at 15:07:14Z, then two pinned sessions retired at 15:07:54Z, among them a lead idle 1m | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | `daemon.log`, read: at 21:38:54Z ten pinned sessions retired at once after `low memory persists after shedding non-pinned`, idle 2m to 5h; the `persists` lines of one spell come whole minutes apart (that day at second 54 from 15:07Z to 21:38Z), so the daemon seems to look about once a minute | ClaudeDevKit, plan memory-growth-after-start
- Re-check: `tail -n 200 ~/.claude/daemon.log | grep 'bg retire'` | safe
- Status: checked

### Claude Code stops an idle background shell command under OS memory pressure (Windows too)
- What happens: When the OS signals critical memory pressure, the session is idle (30 min, not checked in the code) and no turn or subagent runs, Claude Code stops a background shell command; the task gets "Background command ... was stopped because the system is running low on memory". On Windows it takes the OS signal as is (the `/proc/meminfo` scarcity check runs only on Linux and WSL), so it can fire with memory free (Zhratva 2026-11-25: 3 GB RAM free, 29 GB commit free, no event 2004). Not the same as closing the session itself (see "A low-memory spell closes idle background sessions"). Checked in the code (strings `DISABLE_BG_SHELL_PRESSURE_REAP`, "running low on memory", "memory-pressure reap" in claude.exe 2.1.332); the 30 min idle value is unchecked.
- Workaround: start Claude Code with `CLAUDE_CODE_DISABLE_BG_SHELL_PRESSURE_REAP=1` in its own environment (set from a shell command it has no effect). The official env-vars doc says it has no effect on Windows; the shipped code runs it there.
- App: background Bash commands, Windows | Claude Code: 2.1.351
- Seen: 2026-11-25 | Zhratva session records; code read in claude.exe 2.1.332; re-check 2026-12-10 (2.1.341), 2026-12-13 (2.1.346), 2026-12-15 (2.1.347), 2026-12-16 (2.1.348) and 2026-12-17 (2.1.351): `DISABLE_BG_SHELL_PRESSURE_REAP` and "running low on memory" still in claude.exe | Zhratva, `MyPC/docs/known-issues.md`
- Seen: 2026-12-18 (2.1.352) | both strings still in claude.exe | ClaudeDevKit, retro
- Seen: 2026-12-19 (2.1.353) | both strings still in claude.exe | ClaudeDevKit, retro
- Seen: 2026-12-23 (2.1.357) | both strings still in claude.exe | ClaudeDevKit, retro
- Seen: 2026-12-25 (2.1.358) | both strings still in claude.exe | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | both strings still in claude.exe | ClaudeDevKit, retro
- Re-check: grep claude.exe for `DISABLE_BG_SHELL_PRESSURE_REAP`; next "stopped because the system is running low on memory" notice | safe
- Status: checked

### Pinned sessions are not closed when idle
- What happens: Pins live in `~/.claude/jobs/pins.json`, a JSON array of short ids (the list `Ctrl+T` toggles in `claude agents`). A pinned session is not retired after 8 h or 1 h of waiting. Low memory can still close it (see "A low-memory spell closes idle background sessions").
- Workaround: the watcher's start script (`start-servers.ps1`) pins the leads it starts, `start-session.ps1` pins the session it starts, and `watch-servers.ps1` pins the live task sessions with an active record (`Add-TaskPins`), the live scheduled sessions and the live sessions `start-session.ps1` started.
- App: background sessions | Claude Code: 2.1.351
- Seen: 2026-12-13, 2026-12-15 (2.1.347), 2026-12-16 (2.1.348) and 2026-12-17 (2.1.351) | `pins.json` holds the leads' ids; no `bg retire` line marked `pinned` without `low memory` | ClaudeDevKit, retro
- Seen: date not stated | check not stated | the watcher's scripts; 2026-12-10 | `pins.json` holds the leads' ids; every `bg retire` line in daemon.log marked `pinned` is also marked `low memory` (one lead, 9d8a1c43, was closed after 21 h idle only then); see "A low-memory spell closes idle background sessions" | ClaudeDevKit, retro
- Seen: 2026-12-18 (2.1.352) | `pins.json` holds the leads' ids; the grep for `pinned` without `low memory` prints nothing | ClaudeDevKit, retro
- Seen: 2026-12-19 (2.1.353) | `pins.json` holds the leads' ids; the grep for `pinned` without `low memory` prints nothing | ClaudeDevKit, retro
- Seen: 2026-12-23 (2.1.357) | `pins.json` holds the leads' ids; the grep for `pinned` without `low memory` prints nothing | ClaudeDevKit, retro
- Seen: 2026-12-25 (2.1.358) | `pins.json` holds the pinned ids; the grep for `pinned` without `low memory` prints nothing | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | the same | ClaudeDevKit, retro
- Re-check: read `~/.claude/jobs/pins.json`; `grep 'bg retire' ~/.claude/daemon.log | grep pinned | grep -v 'low memory'` should print nothing | safe
- Status: checked (2026-12-30)

### The app's «waits for you» dot comes from Claude's own reading of the last reply
- What happens: After each turn of a background session Claude Code writes a summary of the last reply: in the job's `~/.claude/jobs/<short id>/state.json` as `state` (`working`, `done`, `blocked`), `detail`, `needs`; the sessions API (`GET /v1/code/sessions/<bridge id>`) shows the same as `external_metadata.post_turn_summary` and top-level `post_turn_summary` with `status_category: need_input`, `needs_action`. The history is in the job's `timeline.jsonl`. It goes by the words of the reply, so it can be wrong: «L: Job», with no question to the owner, got `needs` «напиши в сесії «Discuss: Технічна співбесіда Google», щоб почати урок» from a status line about another session, and the desktop app showed the orange dot. The link between `need_input` and the dot is inferred from this one match, not documented. In the leads' timelines of 2026-12-18 to 24, replies with a question block or count line were `blocked` in 199 of 203; replies with no question but a line «Чекає на тебе» about a talk in 45 of 102; other status replies in 8 of 158; a «Без змін» reply after a `blocked` one stayed `blocked` in 17 of 46. It cannot be cleared from outside: `PUT /v1/code/sessions/<id>` with `external_metadata.post_turn_summary` or `post_turn_summary` returned 200 and changed nothing (throwaway session). The owner says he can mark the session read in the app by hand and the dot goes. Not reproduced on demand: 20 throwaway haiku sessions told to print such a status gave `done` or `working`. The agent view docs (https://code.claude.com/docs/en/agent-view) say the model writes a fresh row summary when each turn ends, and "needs input" means Claude waits on something only the user can provide.
- Workaround: with no question to the owner, write no words that say something waits on him. No switch found: the docs pages agent-view, settings, env-vars, desktop and remote-control name none (the end of env-vars and of desktop and the settings reference were not read; issue search page 1 of 5 showed no request for a switch). `CLAUDE_CODE_DISABLE_AGENT_VIEW=1` turns off agent view and `--bg` whole, so it is no way out. Two undocumented variables seen in the binary, `CLAUDE_CODE_CLASSIFIER_SUMMARY=0` and `CLAUDE_CODE_BG_CLASSIFIER_MODEL=none`, set through `env` of a `--settings` file on throwaway haiku sessions that asked a real question, changed nothing: both stayed `blocked` / `need_input` as the control did (not checked: whether the values reached the classifier).
- App: background sessions, desktop app | Claude Code: 2.1.358
- Seen: 2026-12-24 (2.1.358) | job files, sessions API, live test on a throwaway session, owner's screenshot | ClaudeDevKit, Lead
- Seen: 2026-12-24 (2.1.358) | docs read, issue search, binary strings, live test of the two variables on throwaway haiku sessions | ClaudeDevKit, Lead
- Seen: 2026-12-25 (2.1.358) | the leads' job files read: the fields are there, the one `blocked` lead has a `needs` line about a question (not compared with its last reply) | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | the job files of three `blocked` leads: each `needs` line is about a question or a wait on the owner (not compared with their last replies) | ClaudeDevKit, retro
- Re-check: read `state`, `detail`, `needs` in `~/.claude/jobs/<short id>/state.json` of an idle lead and compare them with its last reply | safe
- Status: checked (2026-12-30)

### In `claude agents --json`, `blocked` with status `idle` means the last reply was read as waiting on the user
- What happens: In `claude agents --json` the state `blocked` with status `idle` means Claude's summary of the last reply read it as waiting on the user (see "The app's «waits for you» dot comes from Claude's own reading of the last reply"). It is still not a denial and not proof of a real question.
- Workaround: show it as idle.
- App: background sessions | Claude Code: 2.1.351
- Seen: 2026-11-14 | check of the output ("Traps (checked 2026-11-14)") | the watcher's hub rules; re-check 2026-12-10 (2.1.341), 2026-12-13 (2.1.346), 2026-12-15 (2.1.347), 2026-12-16 (2.1.348) and 2026-12-17 (2.1.351): live idle leads listed `status` idle, `state` blocked | ClaudeDevKit, retro
- Seen: 2026-12-18 (2.1.352) | a live idle lead listed `status` idle, `state` blocked | ClaudeDevKit, retro
- Seen: 2026-12-19 (2.1.353) | live idle leads listed `status` idle, `state` blocked | ClaudeDevKit, retro
- Seen: 2026-12-23 (2.1.357) | one idle lead listed `status` idle, `state` blocked; three other idle leads listed `status` idle, `state` working (so an idle session is not always `blocked`) | ClaudeDevKit, retro
- Seen: 2026-12-24 (2.1.358) | job files and timelines of the leads | ClaudeDevKit, Lead
- Seen: 2026-12-25 (2.1.358) | one idle lead listed `status` idle, `state` blocked; other idle leads `working` or `done` | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | one idle lead listed `status` idle, `state` blocked; another idle lead `working` | ClaudeDevKit, retro
- Re-check: `claude agents --json` | safe
- Status: checked (2026-12-30)
- History: until 2026-12-24 the entry said the state only means the turn ended.

### Other sessions listed as `blocked` or `done` in `claude agents --json`
- What happens: An entry with no `pid` is not live. An idle session whose process died stays `done`. A session closed on low memory shows `blocked` with no pid. A session that hit the usage limit keeps its process and is listed `blocked`, so the list cannot tell it from an idle one. The word `blocked` has three meanings: the last reply read as waiting on the user (see the entry above), closed on low memory, usage limit.
- Workaround: detect the usage limit in the transcript: its last entry is a synthetic assistant message with `apiError` usage_limit_reached (older: `error` rate_limit).
- App: background sessions | Claude Code: unknown
- Seen: date not stated | check not stated | the watcher's scripts, `sessions.py`; 2026-12-10 (2.1.341) | a session retired on low memory (daemon.log, f133a480) is listed `blocked` with no pid; the usage-limit and died-process parts were not re-seen | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | a lead retired on low memory the same day (daemon.log) is listed `blocked` with no pid; the usage-limit and died-process parts were not re-seen | ClaudeDevKit, retro
- Re-check: `claude agents --json` next to the transcript tail of a session that hit the limit | safe
- Status: doubtful

### The usage-limit notice gives its reset time in `rate_limit_info`
- What happens: The usage-limit notice in a transcript is a synthetic assistant entry with `apiError` `usage_limit_reached`. Its `apiErrorParams.rate_limit_info` holds `resetsAt` (epoch seconds), `rateLimitType` (e.g. `five_hour`) and `status` `rejected`. Its text reads "You've hit your 5-hour limit · resets 7:10pm (Europe/Copenhagen)".
- Workaround: read `resetsAt` for the reset time, not the clock text.
- App: background sessions, `claude` CLI | Claude Code: 2.1.325
- Seen: 2026-11-15 | read of the transcript (fields checked 2026-11-23, `resetsAt` = 18:10 UTC) | ClaudeDevKit, session 90f30cba; re-check 2026-12-10: the same fields in later notices up to 2026-11-27 (2.1.332), also `rateLimitType` `seven_day` ("You've hit your weekly limit"); no newer notice found | ClaudeDevKit, retro
- Seen: 2026-12-25 (2.1.358), read 2026-12-30 | a `five_hour` notice with `resetsAt`, `rateLimitType`, `status` `rejected`, and also `overageStatus` and `limit_kind` | ClaudeDevKit, retro
- Re-check: `grep -o 'rate_limit_info.\{0,160\}' <transcript>.jsonl` on the next transcript with `usage_limit_reached` | safe
- Status: checked

### A session stopped by the usage limit does not go on after the reset
- What happens: A session stopped by the usage limit writes nothing after its reset time until an incoming message arrives. In transcript 90f30cba the notice came at 17:12 UTC, the reset was at 18:10 UTC, and the next entry was the owner's message at 20:49 UTC. The incoming message may be one the owner did not type, "I hit my usage limit while you were working, but it has reset now. Please continue from where you left off.": seen about 1.5 min after a reset in a desktop app session (`turnOrigin` `host_synthetic`, 2.1.321) and in a background session (`textNotTyped: true`, 2.1.332). What makes a client send it (by itself or on the owner's click) is not known.
- Workaround: the watcher sends the session a «go on» message after the reset (`watch-servers.ps1` of the watcher, LIMIT-RESUME; ClaudeDevKit `docs/features/start-leads-at-logon-and-heal-them.md`).
- App: background sessions, `claude` CLI | Claude Code: 2.1.325
- Seen: 2026-11-15 | read of the transcript (entries after the notice checked 2026-11-23) | ClaudeDevKit, session 90f30cba; re-check 2026-12-10: in a983566f (2.1.332, 2026-11-27) the next entry after the reset was another session's message; the continue message in c82acbab (2026-11-14) and 2be89e59 (2026-11-27) | ClaudeDevKit, retro
- Seen: 2026-12-25 (2.1.358), read 2026-12-30 | notice 11:09Z, reset 11:10Z, the next entry after it a background task's notification at 11:14Z (so an incoming event that is no message also counts) | ClaudeDevKit, retro
- Re-check: in a transcript with a limit notice, list the entries after its `resetsAt` time: `grep -n '"timestamp"' <transcript>.jsonl` and read the lines after the notice | safe
- Status: checked

### A session with a background shell shows as busy
- What happens: `claude agents --json` shows `status: busy` while a background shell runs, also after the turn ended. The session's own process file `~/.claude/sessions/<pid>.json` says `status: shell` then (within about 0.5 s of the turn's end), `busy` during a turn or while a helper runs, `idle` with no shell, turn or helper. The same for a shell started by the Bash tool and by the PowerShell tool (both kind `local_bash` in the job's `inFlight.kinds`).
- Workaround: read the process file (as the watcher does).
- App: background sessions, Windows | Claude Code: 2.1.357
- Seen: 2026-11-20 | measured from transcripts | ClaudeDevKit, `docs/findings/idle-wake-cost.md`
- Seen: 2026-12-24 (2.1.357) | live test, three throwaway haiku `claude --bg` sessions (`bypassPermissions`), files polled every 0.5 s | ClaudeDevKit, `plans/move-with-shell.md` (deleted, in commit 0d4f527e)
- Re-check: `claude agents --json` and the process file while a throwaway session runs a background shell (starts a session) | owner-only
- Status: checked (2026-12-24)
- History: until 2026-12-24 the entry said only that such a session shows as busy and one with none as idle, with no workaround.

### A background shell outlives `claude stop` and a resume with `/clear`
- What happens: A background shell started by the Bash tool kept running through `claude stop`, the resume with `/clear` and a further stop and resume: the same process (same pid). The resumed job listed it in `inFlight` and `fan` with the same id within about 1-5 s, and TaskStop with that id in the twice resumed session stopped the process. A shell started by the PowerShell tool was not taken through a stop and resume. So after the `/clear` resume the session shows `busy`, never `idle`, in `claude agents` (its process file says `shell`, see "A session with a background shell shows as busy"), and a wait for `idle` runs out. `servers.log` 2026-12-23 18:54:44 MOVE-FALLBACK "the /clear turn did not end in 120 s", of a session with two background servers, fits this (not reproduced for that session).
- Workaround: do not wait for `idle` after the `/clear` resume; read the process file. Stop a shell that must not stay with TaskStop and its id.
- App: background sessions, Windows | Claude Code: 2.1.357
- Seen: 2026-12-24 (2.1.357) | live test, three throwaway haiku `claude --bg` sessions (`bypassPermissions`), files polled every 0.5 s; the `servers.log` line was not part of the test | ClaudeDevKit, `plans/move-with-shell.md` (deleted, in commit 0d4f527e)
- Re-check: a throwaway session with a background shell, `claude stop`, resume with `/clear`, check the shell's pid and the job's `fan` (starts a session) | owner-only
- Status: checked (2026-12-24)

### A job's `inFlight.tasks` counts scheduled timers and monitors too, and `kinds` lists each kind once
- What happens: In `~/.claude/jobs/<id>/state.json` the field `inFlight` holds `tasks` (a count) and `kinds` (a list of kinds). `tasks` counts scheduled timers (`CronCreate`, kind `session_cron`) and monitors (kind `monitor`) as well as helpers (kind `local_agent`) and background commands (kind `local_bash`). `kinds` names each kind once, not per task. Polled every second: a timer and two background Bash commands gave `{"tasks":3,"queued":0,"kinds":["local_bash","session_cron"],"drainableMonitors":0}`, and when the commands ended `{"tasks":1,"queued":2,"kinds":["session_cron"]}`; a timer and a Monitor gave `{"tasks":2,"kinds":["monitor","session_cron"],"drainableMonitors":0}`; an idle lead with only an hourly cron gave `{"tasks":1,"kinds":["session_cron"]}` with process status idle. `local_agent` was seen in other sessions' files, not in this test. So `tasks > 0` is no sign of work; a kind other than `session_cron` and `monitor` is.
- Workaround: read `kinds`, not `tasks` (`_tasks` in `plugins/dev-kit/scripts/title_count.py` does).
- App: background sessions | Claude Code: 2.1.336
- Seen: 2026-12-19 | live test on this PC, `state.json` polled every second | ClaudeDevKit, title-timer worktree
- Re-check: start a throwaway background session with a `CronCreate` timer, read `inFlight` in its `state.json` (starts a session) | owner-only
- Status: checked (2026-12-19)

### A job's `fan` lists its background tasks one by one
- What happens: In `~/.claude/jobs/<short id>/state.json` the field `fan` holds one item per background task: `{id, kind: "shell"|"agent", label, startedAt, doneAt}`. The label of a shell is its command text (seen for Bash and PowerShell), `id` is the task id TaskStop takes, and a finished item may stay in the list with `doneAt`. When a helper ended its turn while a background command of its own still ran, `inFlight.kinds` listed only `local_bash` (no `local_agent`), with the job's `state` still `working`, for about 37 s until that command ended and the helper went on.
- Workaround: none needed; read `fan` for the single tasks (`inFlight` has only a count and kinds, see "A job's `inFlight.tasks` counts scheduled timers and monitors too, and `kinds` lists each kind once").
- App: background sessions, Windows | Claude Code: 2.1.357
- Seen: 2026-12-24 (2.1.357) | live test, three throwaway haiku `claude --bg` sessions (`bypassPermissions`), `state.json` polled every 0.5 s | ClaudeDevKit, `plans/move-with-shell.md` (deleted, in commit 0d4f527e)
- Re-check: a throwaway session with a background shell and a helper, read `fan` in its `state.json` (starts a session) | owner-only
- Status: checked (2026-12-24)

### The host kills a background Bash run after 2 hours
- What happens: The host kills a background Bash run after 2 hours (a 125-minute run was killed at 120). The Monitor tool caps at 30 minutes. So a watcher inside a session cannot stay armed without re-arming, and each re-arm was a paid cold turn.
- Workaround: the watcher runs outside the session (the watcher).
- App: background sessions, Bash tool | Claude Code: unknown
- Seen: 2026-11-15 | measured from transcripts and `servers.log` | ClaudeDevKit, `docs/findings/idle-wake-cost.md`; re-check 2026-12-16: the file holds the same measurement (a read of the record, not a new run) | ClaudeDevKit, retro
- Seen: 2026-12-18 | the file holds the same measurement (a read of the record, not a new run) | ClaudeDevKit, retro
- Seen: 2026-12-19 (2.1.353) | the file holds the same measurement (a read of the record, not a new run) | ClaudeDevKit, retro
- Seen: 2026-12-23 (2.1.357) | the file holds the same measurement (a read of the record, not a new run) | ClaudeDevKit, retro
- Seen: 2026-12-25 (2.1.358) | the file holds the same measurement (a read of the record, not a new run) | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | the same | ClaudeDevKit, retro
- Re-check: read `docs/findings/idle-wake-cost.md` data | safe
- Status: checked

### The Bash tool's `timeout` parameter does not limit a background command
- What happens: A Bash call with `run_in_background: true` and a `timeout` is not stopped when that time passes. `sleep 30; echo "survived the limit"` with `timeout` 5000 ran to its end, exit code 0, and printed the line.
- Workaround: none by the parameter; a limit on a background command has to come from inside the command or from whoever waits on it. For the `timeout` utility on Windows see "The `timeout` utility's expiry may kill every Claude session on Windows".
- App: Bash tool, background commands | Claude Code: 2.1.351
- Seen: 2026-12-08 | live test | ClaudeDevKit, retro session 16ac6b3d; 2026-12-10 (2.1.341), 2026-12-13 (2.1.346), 2026-12-15 (2.1.347), 2026-12-16 (2.1.348) and 2026-12-17 (2.1.351) | the same live test, line printed, exit code 0 | ClaudeDevKit, retro
- Seen: 2026-12-18 (2.1.352) | the same live test, exit code 0 | ClaudeDevKit, retro
- Seen: 2026-12-19 (2.1.353) | the same live test, line printed, exit code 0 | ClaudeDevKit, retro
- Seen: 2026-12-23 (2.1.357) | the same live test, line printed, exit code 0 | ClaudeDevKit, retro
- Seen: 2026-12-25 (2.1.358) | the same live test, exit code 0 | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | the same live test in a subagent, line printed, exit code 0 | ClaudeDevKit, retro
- Re-check: `sleep 30; echo "survived the limit"` in the Bash tool with `run_in_background: true` and `timeout: 5000`; the line should still be printed | safe
- Status: checked (2026-12-30)

### A CronCreate job can outlive a lead restart
- What happens: A job made with `CronCreate` can still exist after a lead is restarted; creating it again blindly made one reminder fire 4 times. A timer also survived `claude stop` followed by `claude --bg --resume`.
- Workaround: check `CronList` first and create the job only if it is gone.
- App: background sessions | Claude Code: 2.1.357
- Seen: 2026-11-20 | seen (a reminder fired 4 times) | ClaudeDevKit
- Seen: 2026-12-23 (2.1.357) | live test, a throwaway haiku background session on Windows, `claude stop` then `claude --bg --resume` | ClaudeDevKit, automatic-switch
- Re-check: create a throwaway job, restart a throwaway session, run `CronList` | owner-only
- Status: checked (2026-12-23)
- History: until 2026-12-23 status doubtful (one sighting of a reminder firing 4 times).

### A fresh background Manager in an existing worktree loads a handoff from its first prompt
- What happens: A fresh background Manager started in an existing worktree loads a handoff file named in its first prompt and can write there.
- Workaround: none needed.
- App: background sessions | Claude Code: unknown
- Seen: 2026-11-14 | live test | ClaudeDevKit
- Re-check: start a throwaway session in a throwaway worktree with a handoff | owner-only
- Status: checked

### `claude rm <id>` does not remove a worktree made by hand
- What happens: `claude rm <id>` removes the session's job state but not a worktree that was made by hand.
- Workaround: remove the worktree with git.
- App: background sessions | Claude Code: unknown
- Seen: date not stated | check not stated | project-lead skill
- Seen: 2026-12-23 | official changelog 2.1.354, not tried: fixed deleting a background session removing its worktree together with the uncommitted changes of another stopped session started inside it; also `claude stop`, `attach`, `logs`, `respawn` and `rm` now accept the full session ID that `/status` shows | https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md, `docs/claude-news/claude-code-changelog.md`
- Re-check: `claude rm` a throwaway session that has a hand-made worktree | owner-only
- Status: doubtful

### `claude respawn <id>` brings back a session Claude Code closed
- What happens: `claude respawn <id>` brings back a task session that Claude Code closed. `claude respawn <short id>` of a session stopped after a `/clear` ran no turn and kept the cleared context. Whether a session cut in mid-turn goes on after a respawn differs between two observations. A session stopped in mid-turn with `claude stop` went on by itself (one turn; 2.1.357). A session killed with `taskkill /T /F` in the middle of a tool call, or cut by a restart of the PC, stood idle and silent after the respawn (2.1.358); after the PC restart, where the results of two searches had come and got no reply, the respawn added only a synthetic "No response requested." line. Whether the way of stopping or the version makes the difference is not checked. A session that only waited for a background command also stays idle (see "A background command or helper cut off with the session's process is reported after a respawn, and no reply follows"). Not checked by a controlled test: a Remote Control, pinned lead. A respawned lead may come back with a marked name (see "A woken session takes the app's title as its own name").
- Workaround: for a session that stands idle, send it a message; the watcher of pc-kit sends one (ClaudeDevKit `docs/features/start-leads-at-logon-and-heal-them.md`, "Work cut by a restart of the PC or a close goes on by itself").
- App: background sessions, Windows | Claude Code: 2.1.358
- Seen: date not stated | check not stated (used in practice) | the watcher's scripts
- Seen: 2026-12-23 (2.1.357) | live test, a throwaway haiku background session (stopped with `claude stop`, not retired by Claude) | ClaudeDevKit, automatic-switch
- Seen: 2026-12-30 (2.1.358) | live test, throwaway background sessions killed with `taskkill /T /F` and respawned; a real restart of the PC the same day | ClaudeDevKit, `plans/memory-growth-after-start.md`
- Re-check: respawn a throwaway session that was retired | owner-only
- Status: checked (2026-12-30)
- History: until 2026-12-23 status doubtful (check not stated). Until 2026-12-30 the entry said, with no condition, that a session stopped in mid-turn went on by itself, and that no workaround was needed.

### A background command or helper cut off with the session's process is reported after a respawn, and no reply follows
- What happens: A background session whose turn was over but that waited for a background command was killed (`taskkill /T /F`) and brought back with `claude respawn <id>`. Claude Code wrote a user entry in its transcript, a `<task-notification>` with "Background shell command didn't finish before the previous session ended" (the same words for helpers). No reply followed, and the session stood idle.
- Workaround: send the session a message; the watcher of pc-kit sends one (ClaudeDevKit `docs/features/start-leads-at-logon-and-heal-them.md`, "Work cut by a restart of the PC or a close goes on by itself").
- App: background sessions, Windows | Claude Code: 2.1.358
- Seen: 2026-12-30 (2.1.358) | live test on a throwaway background session, transcript entry | ClaudeDevKit, `plans/memory-growth-after-start.md`
- Re-check: kill a throwaway background session that waits for a background command with `taskkill /T /F`, respawn it, read the end of its transcript (starts a session) | owner-only
- Status: checked (2026-12-30)

### A killed background session is not brought back: `failed` when mid-turn with its folder gone, `done` when idle
- What happens: A background session whose process tree was killed in mid-turn and whose working folder is gone gets `state: failed` in its job file and is not brought back. A killed idle one (`state: done`) was not brought back within 30 s and keeps `state: done`.
- Workaround: none; bring a session back with `claude respawn <id>` or a resume (see "`claude respawn <id>` brings back a session Claude Code closed").
- App: background sessions | Claude Code: 2.1.352
- Seen: 2026-12-18 | live tests, throwaway `claude --bg` sessions (haiku), job file read | ClaudeDevKit, `plans/talk-title-unknown.md`
- Re-check: kill the process tree of a throwaway idle background session, read its job `state` after 30 s (starts a session) | owner-only
- Status: checked (2026-12-18)

### Resuming without `-n` renames the session after its first prompt
- What happens: A resume without `-n` renamed the session after its first prompt.
- Workaround: not known to hold. `-n` was seen to keep the name, but any flag on a `--resume` is said to start a copy (see "`claude --bg --resume <id>` with any other flag starts a copy"); the watcher's resume passes no flag (`resume-lib.ps1`).
- App: background sessions | Claude Code: unknown
- Seen: 2026-11-23 | live test | ClaudeDevKit, the plan restart-notice (deleted, in commit 4856803)
- Re-check: resume a throwaway session with and without `-n` | owner-only
- Status: doubtful (2026-12-24)
- History: until 2026-12-24 the workaround read "a resume keeps the name with `-n` (the watcher's resume does)".

### The host's worktree guard blocks writes to the main checkout from another worktree
- What happens: Writes to the main checkout from outside the session's own worktree are blocked, also for a subagent (a coder sent to the main checkout was blocked four times in a minute). Shell edits were half-applied. The guard is Claude Code's own background-session check: an edit from a background session that is not in a worktree yet is refused with "This background session hasn't isolated its changes yet. Call EnterWorktree first so edits land in a worktree instead of the shared checkout, then retry this edit ..." (the text is in claude.exe 2.1.332, not in any repo hook or plugin). Whether the older "from another worktree" blocks came from the same check was not told by their text. The guard does not hold for every session: a background `bypassPermissions` session whose own folder is a worktree (not entered with `EnterWorktree`) ran `git status`, a commit and a file write with the Write tool in another worktree under `.claude/worktrees/` and in one beside the repository, and a shell edit in the second one; the host refused none of it. Not tested: a session that entered its worktree with `EnterWorktree` (the refusal above is on record for it).
- Workaround: edit in a throwaway worktree, or call `EnterWorktree` first (a stopgap: re-read after each edit).
- App: background sessions, Claude Code | Claude Code: 2.1.351
- Seen: 2026-12-18 | live test in two throwaway worktrees, removed after: git, a commit and writes in another worktree passed in a background bypassPermissions session (Claude Code version not recorded) | ClaudeDevKit, the plan ideas-1218 (deleted, in commit 4d0fcfd3) item 6
- Seen: 2026-12-17 | the text is still in claude.exe 2.1.351 (`grep -a -c` gives 1) | ClaudeDevKit, retro
- Seen: 2026-12-16 | the text is still in claude.exe 2.1.348 (`grep -a -c` gives 1) | ClaudeDevKit, retro
- Seen: 2026-12-15 | the text is still in claude.exe 2.1.347 (`grep -a -c` gives 1); a related refusal seen live the same day, for a git command of a worktree-isolated session aimed at the main checkout: "This session is isolated in the worktree <path>, but this command runs git outside it, in the shared checkout or another worktree (<path>). Refusing to run it ..." | ClaudeDevKit, retro
- Seen: 2026-12-13 | the text is still in claude.exe 2.1.346 (`grep -a -c` gives 1) | ClaudeDevKit, retro
- Seen: 2026-11-18 | seen in Zhratva; a coder case on 2026-11-21 | Zhratva, ClaudeDevKit; 2026-11-27 | error text, and the same text found in claude.exe 2.1.332 (`grep -c "isolated its changes yet"` gives 2) | ClaudeDevKit, lead session a983566f; 2026-12-10 | the text is still in claude.exe 2.1.341 (`grep -a -c` gives 1) | ClaudeDevKit, retro
- Seen: 2026-12-18 (2.1.352) | the text is still in claude.exe (`grep -a -c` gives 1) | ClaudeDevKit, retro
- Seen: 2026-12-19 (2.1.353) | the text is still in claude.exe (`grep -a -c` gives 1) | ClaudeDevKit, retro
- Seen: 2026-12-23 (2.1.357) | the text is still in claude.exe (`grep -a -c` gives 1) | ClaudeDevKit, retro
- Seen: 2026-12-23 | official changelog 2.1.354, not tried: fixed a background subagent with its own worktree editing the main checkout when it had changed nothing yet and was resumed after a usage or turn limit | https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md, `docs/claude-news/claude-code-changelog.md`
- Seen: 2026-12-25 (2.1.358) | the text is still in claude.exe (`grep -a -c` gives 1) | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | the text is still in claude.exe (`grep -a -c` gives 1) | ClaudeDevKit, retro
- Re-check: `grep -c "isolated its changes yet" <claude.exe>` | safe
- Status: checked
- History: until 2026-11-28 the source of the guard was unknown (status doubtful).

### After `EnterWorktree` in a background session, every Bash call of a subagent it starts is refused
- What happens: In a background session that entered its worktree with `EnterWorktree`, every Bash call of a subagent started after that is refused: the working directory resolves to the shared checkout, and a command with a leading `cd` is refused too. The exact error text was not recorded. Related: see "The host's worktree guard blocks writes to the main checkout from another worktree".
- Workaround: run the helpers that need a shell before `EnterWorktree`.
- App: background sessions, subagents, Bash tool, Windows | Claude Code: 2.1.357
- Seen: 2026-12-24 (2.1.357) | refusals reported by the retro scan, seen twice the same day, not re-run by the keeper | retro sessions
- Re-check: in a throwaway background session call `EnterWorktree`, then have a subagent run `git status` in the Bash tool (starts a session and a subagent) | owner-only
- Status: checked (2026-12-24)

### `env` in a `--settings <file>` wins over `env` in the user `settings.json` for a `claude --bg` session
- What happens: For a `claude --bg` session, a variable set in `env` of a file passed with `--settings <file>` wins over the same variable in `env` of the user `~/.claude/settings.json`.
- Workaround: none needed; to give one background session its own env value, put it in its `--settings` file.
- App: background sessions, `claude` CLI | Claude Code: 2.1.346
- Seen: 2026-12-14 | live test | ClaudeDevKit, the plan pc-service-idle-move (deleted, in commit 444c8940) "Route search 2"
- Re-check: start a throwaway `claude --bg` session with `--settings` holding a different `env` value than the user settings, ask it to print the variable (starts a session) | owner-only
- Status: checked

### Claude Code's built-in idle compaction did not fire in a `--bg` session
- What happens: The built-in idle compaction (settings `idleCompaction`, env `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS` and others) did not fire in a CLI `--bg` session in two live tests: 75 min and 2 h 24 min idle, min tokens 1000, the second also with `precomputeCompactionEnabled`. Its strings in claude.exe name a host verdict, so it is likely driven by a host app (the desktop app); not checked.
- Workaround: none; PC Service uses the built-in auto compact by window instead (see "`CLAUDE_CODE_AUTO_COMPACT_WINDOW` in the environment wins over `modelSettings.<model>.autoCompactWindow`").
- App: background sessions, `claude` CLI | Claude Code: 2.1.346
- Seen: 2026-12-14 | live tests, no compaction after the idle time | ClaudeDevKit, the plan pc-service-idle-move (deleted, in commit 444c8940) "Live test of the built-in idle compaction"
- Re-check: none cheap (hours of idle) | owner-only
- Status: doubtful

### An owner message to a background session can get only a synthetic "No response requested."
- What happens: An owner message to a background session got no model answer, only an assistant entry with model `<synthetic>` and the text "No response requested.", 3.6 min after the message. Between the two the session's folder had changed (a data folder of the repo, then a worktree). Cause not checked; a host restart or a move of the session is assumed. The owner's next message got a normal turn, and the edit from the unanswered one was acted on there. Compare "The host forces a visible reply on some wake-ups, and an empty turn is not accepted", where the same words came from the lead on a forced wake-up.
- Workaround: the owner writes again.
- App: background sessions | Claude Code: 2.1.346
- Seen: 2026-12-13 | transcript read, lines 181-219 | Zhratva, session be7f85e4
- Re-check: none cheap | owner-only
- Status: checked (2026-12-13)

### A tool call stopped while running reads "rejected", with a correction that it may have run
- What happens: When the owner interrupts a turn, a tool call that was running gets the result "The user doesn't want to proceed with this tool use. The tool use was rejected (...)" followed by "Correction to the text above: this call was stopped while running, not refused before it ran. It may have run in part or in full, and its changes may have been written. No permission prompt was involved. Work it started elsewhere (...) may still be running, so check before starting the same work again." A call of the same moment that had not started (an `Agent` call) got the plain rejection only, its transcript line holding `toolDenialKind: user-rejected`, `toolDenialBeforeRun: true`, `toolCallEnded: stopped_before_run`. "[Request interrupted by user]" follows.
- Workaround: none needed; read the whole result before redoing the call.
- App: background sessions, tools | Claude Code: 2.1.358
- Seen: 2026-12-24 (2.1.358) | transcript read (a `browser_batch` call stopped while running, an `Agent` call stopped before) | Job, scheduled session 2b6db92f
- Seen: 2026-12-30 (2.1.358) | the text is in main transcripts on disk (a read of the record, not a new run) | ClaudeDevKit, retro
- Re-check: `grep -c "this call was stopped while running" <transcript>.jsonl` | safe
- Status: checked (2026-12-30)

### Claude Code reminds the model to speak in a long silent turn, and the model then writes a step note
- What happens: Claude Code adds the attachment `silent_turn_reminder` ("The user hasn't heard from you in a while — say in a few words what you're doing, then continue.") to a long silent turn, and the model then writes a step note. Two pairs of opus `claude --bg` sessions, 16 short Bash calls each: 0 reminders with the env variable of the workaround, 2 without it, in both pairs. With the value 20 there was one reminder (one run). Haiku got none by default in one run of 13 calls, but a hook refused those commands, so that run says nothing about haiku.
- Workaround: `CLAUDE_CODE_SILENT_TURN_REMINDER_SECONDS`=999999 through `env` in settings stops the reminder; set in the owner's `~/.claude/settings.json` since 2026-12-29. Not tested: the value 0 on opus, the `_TURNS` and `_TEXT` variables.
- App: background sessions, `claude` CLI | Claude Code: 2.1.358
- Seen: 2026-12-29 | live test | ClaudeDevKit, «Discuss: Накопичені дефекти» (`plans/collected-defects.md`)
- Re-check: a pair of throwaway opus `claude --bg` sessions with and without the variable, 16 short Bash calls each, count `silent_turn_reminder` in the transcripts (starts sessions) | owner-only
- Status: checked (2026-12-29)

## Messages between sessions

### A send to a stopped session fails at the sender and is not queued
- What happens: A `SendMessage` to a stopped (or restarting) session fails at the sender and is not queued. Error text: "No agent named ... is reachable", or over Remote Control "HTTP 409 ... Session ... is not active". After a resume a send to the same name is delivered and answered. A restarting lead is unreachable about 10 s in practice. Any failed send is a refusal before delivery: in a scan of 2461 `SendMessage` calls in 3591 transcripts (21 days) 29 failed, the result JSON shows `success:false` and `is_error` is never set. Kinds: "No agent named ... is reachable" 11; "N agents are named X. Re-send with the ref" 5; "Not delivered to Claude Desktop session local_...: session not found (delivery: undelivered)" 4; "Failed to send to uds:...: ENOINBOX ... refusing to send" 3; "HTTP 409 ... not active" 2; "needs a one-time confirm before this send. Re-send with the ref" 1. None of the 29 was seen delivered; 18 were re-sent successfully 2-76 s later by the sender (one unsure text match, likely a copy). No timeout kind was seen. So in what was seen a retry after a failed send does not double-deliver; the tool's own description says a successful send means the message reached that session.
- Workaround: send the same message again after the target is back (see `plugins/dev-kit/skills/manager/SKILL.md`, "A task from the project lead", for the retry steps). The Lead still handles a word-for-word repeat of its last message from that session once (`plugins/dev-kit/skills/project-lead/restarts.md`, the bullet "A message to a stopped session fails at the sender").
- App: `SendMessage` tool, background sessions, Remote Control | Claude Code: unknown
- Seen: 2026-11-23 | live test with a throwaway background session | ClaudeDevKit, the plan restart-notice (deleted, in commit 4856803); 2026-12-03 | transcript scan, result JSON | ClaudeDevKit, plan double-report; 2026-12-13 (2.1.346) | error text "No agent named 'Discuss: <name> <date>' is reachable. Use ListAgents to see everyone you can message." on a send to a «Discuss:» session the sender then took as closed; the `ListAgents` call right after listed no such session | Zhratva, a Manager, session 5d2acef6; 2026-12-15 (2.1.347) | error text "No agent named 'L: Zhratva' is reachable. Use ListAgents to see everyone you can message." at 14:16Z, while the watcher log shows that lead down (13:56 to 15:25 local); the `ListAgents` call right after did not list it | Zhratva, «Discuss: Картка нового типу страви», session 83037e3f; 2026-12 (day and version not given) | error text "No agent named 'Discuss: Назад на телефоні' is reachable. Use ListAgents to see everyone you can message."; whether the target was stopped or named otherwise was not told | Zhratva, Manager session
- Seen: 2026-12-24 23:34Z (2.1.358) | error text "No agent named 'Discuss: База знань та ідеї' is reachable.\nUse ListAgents to see everyone you can message." (`success: false`) on a send to a «Discuss:» name; whether that session was stopped, renamed or not yet started was not checked | ClaudeDevKit, session 8ca30a50
- Seen: 2027-01-01 (day of the hand-over; day and version of the calls not given) | error text "No agent named 'L: ClaudeDevKit' is reachable. Use ListAgents to see everyone you can message." from a task session (the "L: " prefix kept in the error), the same for 'Interaction: Розробка додавання точок' and 'Discuss: Назви рецептів'; whether the targets were stopped or named otherwise was not checked | retro scan, session logs, project not given
- Re-check: throwaway background session, `claude stop <id>`, send to it with a one-shot `claude -p --no-session-persistence --model haiku --safe-mode --tools SendMessage`, read the error; resume and send again | owner-only
- Status: checked
- History: 2026-11-16, live test with a throwaway session: only "No agent named ... is reachable" was seen. On 2026-11-23 the second text appeared over Remote Control.

### A message to a busy session is absorbed into its running turn at the next tool-result boundary
- What happens: Three messages sent by one-shot `claude -p` (`SendMessage`) to a busy background haiku session were taken into its running turn at its next tool-result boundary; no next turn followed. In the transcript each message is first a `queue-operation` enqueue, then removed with reason `absorbed_mid_turn`, then recorded as `type: "attachment"`, `attachment.type: "queued_command"`, `isMeta: true`, `commandMode: "prompt"`, `origin: {"kind":"peer","from":"uds:...","name":...,"fromMode":"bypass","body":...,"verifiedLocal":true}`, with no `turnOrigin`. The model sees a system reminder "Another Claude session sent a message while you were working". An idle receiver starts a new turn: a throwaway background haiku session (`claude --bg`, no Remote Control) listed idle in `claude agents --json` got a `SendMessage` from a one-shot `claude -p --model haiku --safe-mode --tools SendMessage`; within seconds its transcript showed a `queue-operation` dequeue, then a `type: "user"` line "Another Claude session sent a message: <cross-session-message ...>", then a new assistant turn answering it. The haiku receiver treated the unrequested peer message with suspicion ("без запиту, нічого не змінено") yet echoed its text.
- Workaround: none needed; a message to a busy session is not lost and needs no second turn, and a message to an idle one starts a turn.
- App: `SendMessage` tool, background sessions, headless `claude -p` | Claude Code: unknown
- Seen: 2026-12-04 | live test, transcript lines | ClaudeDevKit, plan mailbox (write-up `merge-test.md` in the job's tmp folder); 2026-12-10 | live test, transcript lines (idle receiver) | ClaudeDevKit, plan shared-scheduler
- Re-check: busy throwaway haiku session, send 2-3 messages with `claude -p`, read the transcript for `absorbed_mid_turn` | owner-only
- Status: checked

### User entries in a transcript carry `turnOrigin`
- What happens: User entries in transcripts carry `turnOrigin`: `human`, `scheduled`, `peer`, `system`, `task_notification`, `sdk`. A prompt that our scripts pass on the command line shows as `human`, so `human` does not prove the owner typed it. The list may not be complete: `host_synthetic` was seen on 2.1.321 (see "A session stopped by the usage limit does not go on after the reset"). A message absorbed into a running turn is an attachment with no `turnOrigin` (see "A message to a busy session is absorbed into its running turn at the next tool-result boundary").
- Workaround: tell our scripts' prompts apart by their text, not by `turnOrigin` (`plugins/dev-kit/scripts/autostart.py`).
- App: Claude Code sessions, Windows | Claude Code: 2.1.357
- Seen: 2026-12-23 | live test, a throwaway haiku background session, transcript read | ClaudeDevKit, automatic-switch
- Seen: 2026-12-25 (2.1.358) | main transcripts of the last 36 hours hold `human`, `peer`, `task_notification`, `system`, `sdk`, `scheduled` | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | main transcripts of the last 36 hours hold `human`, `task_notification`, `peer`, `scheduled` | ClaudeDevKit, retro
- Re-check: `grep -o '"turnOrigin":"[a-z_]*"' <transcript>.jsonl` on a recent transcript | safe
- Status: checked (2026-12-30)

### What the owner sees in a session's chat is not the whole transcript
- What happens: A session's JSONL holds more than the chat shows. It has `type: "user"` lines for incoming cross-session messages («Another Claude session sent a message: <cross-session-message ...>», also the Watcher's `[EVT-...] Watcher: Mailbox: ...` event text), next to tool-call entries and hook or system text (see "A message to a busy session is absorbed into its running turn at the next tool-result boundary" for how such messages are recorded). The owner reports that in his chat (the desktop app, and Claude on the phone via Remote Control) he does not see incoming cross-session messages or their metadata; he sees the session's own text. Not checked: whether `SendMessage` tool-call summaries and hook output show in the chat.
- Workaround: never show transcript lines to the owner as "what you saw"; show only the session's own text, or say what the transcript holds and that the app may hide it.
- App: desktop app, phone app, Remote Control | Claude Code: unknown
- Seen: 2026-12-13 | owner's report, not verified by a check | ClaudeDevKit, the plan discuss-english-labels (deleted, in commit 4d0fcfd3)
- Re-check: after a cross-session message reaches a session, look at that session's chat in the desktop app and on the phone | owner-only
- Status: doubtful

### `SendMessage` needs the exact session name; a near name fails with "Did you mean"
- What happens: `SendMessage` to a name that is not exactly a listed session name fails with "No agent named 'Discuss: <name>' is reachable. Use ListAgents to see everyone you can message." (several sessions). When a close name exists the error adds a hint: addressed as 'P: Prishch' it said "Did you mean: L: Prishch?"; addressed as 'M: <name> [c2d636]' (a name with a short-id suffix) it said "Did you mean: M: <name>?". So the old role letter is not part of the name. A full session id is not accepted either: a send to the `sessionId` of a running background session (listed busy in `claude agents --json`) failed with "No agent named '<session id>' is reachable. Use ListAgents to see everyone you can message." A name with a `[ref]` suffix was accepted when two sessions shared the name (see "Two sessions can share one name during a refresh"). Whether a «Discuss:» name was missing because the session was stopped or because the name differs was not told by the error.
- Workaround: take the exact name from `ListAgents` (or `claude agents --json`) before sending; send to the hinted name.
- App: `SendMessage` tool | Claude Code: unknown
- Seen: 2026-11-27 | error texts in the retro scan of 2026-11-27 | several sessions; 2026-12-07 | full session id refused, transcript result | Prishch, L: Prishch (e511fb07)
- Seen: 2026-12 (day and version not given) | the same "No agent named '<name>' is reachable. Use ListAgents..." text on a send to a Lead's name and to a plain id | retro slot report, project and session not given
- Re-check: none cheap (needs a session to send from) | owner-only
- Status: checked
- History: on 2026-11-27 a `[ref]` suffix was read as not part of the name ('M: <name> [c2d636]' got "Did you mean: M: <name>?"); on 2026-12-07 'name [ref]' was delivered.

### A send to a live, idle lead can fail with "No agent named ... is reachable" and the error drops the "L: " prefix
- What happens: A one-shot `claude -p` (haiku, `SendMessage` only) sending to the live, idle background lead "L: ClaudeDevKit" (Remote Control, listed by `ListAgents`) failed intermittently with "No agent named 'ClaudeDevKit' is reachable". The error names the lead WITHOUT the "L: " prefix, while a send to a name that does not exist keeps the prefix in the error ('L: ClaudeDevKitQ', 16 runs, see "`SendMessage` needs the exact session name; a near name fails with "Did you mean""). In the watcher log of 2026-12-07..10, 33 of 80 sends to that lead failed (in the same window L: Job 48 sends, 0 failed; L: Zhratva 26/0; L: Prishch 14/0). All those failures fell while the lead was idle between turns (0 of 21 sends during its busy turns failed). The same unchanged message went through 2-3 min later. The log shows no restart, handoff or second session of that name. It is not one lead's trouble: on 2026-12-13 the lead "L: Zhratva" (session 0b61f46b) had 37 `WAKE-FAILED` lines between 08:19 and 14:44 local: 31 "No agent named 'Zhratva' is reachable" (the resend after 30 s had failed too) and 6 "not taken after 3 sends; a mail is not pushed, dropped"; in the same session 27 messages were sent and taken. That day "L: ClaudeDevKit" had 56 sends and no `WAKE-FAILED`. So a message can stay undelivered through every resend. Idle or busy was not checked for 2026-12-13. The cause inside Claude Code is unknown.
- Workaround: none; only a stopgap in `watch-servers.ps1` of the watcher: one resend after 30 s (the watcher's release 0.1.63), up to 3 tries per message, after which a mail is dropped. For the retry rule see the entry on a send to a stopped session.
- App: `SendMessage` tool, background sessions, Remote Control, headless `claude -p` | Claude Code: 2.1.351
- Seen: 2026-12-16 (watcher log read on 2026-12-17) | 6 `WAKE-FAILED` lines, all for "L: Zhratva", the same "No agent named 'Zhratva' is reachable"; none yet dated 2026-12-17 | ClaudeDevKit, retro
- Seen: 2026-12-15 and 2026-12-16 (2.1.347, 2.1.348) | watcher log: 5 `WAKE-FAILED` lines, all for "L: Zhratva", "No agent named 'Zhratva' is reachable"; other sends to it were taken between them, some on the resend | ClaudeDevKit, retro
- Seen: 2026-12-10 (2.1.341) | watcher log read (`servers.log` 2026-12-09/10) and 16 one-shot runs with a non-existing name | ClaudeDevKit, the plan lead-wake-fail (deleted, in commit 444c8940)
- Seen: 2026-12-13 | watcher log read on 2026-12-15 (`servers.log`, lines of session 0b61f46b) | ClaudeDevKit, retro (Zhratva's lead)
- Seen: 2026-12-17 (watcher log read on 2026-12-18, CLI then 2.1.352) | 2 `WAKE-FAILED` lines, both "L: Zhratva", "No agent named 'Zhratva' is reachable" | ClaudeDevKit, retro
- Seen: 2026-12-19 (2.1.353) | watcher log read: no `WAKE-FAILED` line after 2026-12-17 21:49 (a read of the record, not a new run) | ClaudeDevKit, retro
- Seen: 2026-12-23 (2.1.357) | watcher log read: the newest `WAKE-FAILED` line it holds is 2026-12-16 18:57, older than sightings already recorded here (the log was likely rotated, not checked); no newer failure | ClaudeDevKit, retro
- Seen: 2026-12-25 (2.1.358) | watcher log read: no newer "No agent named" `WAKE-FAILED` than 2026-12-17 21:49 (the `WAKE-FAILED` lines of 2026-12-25 are the usage limit) | ClaudeDevKit, retro
- Seen: 2026-12-25 02:51 local (2.1.358), read 2026-12-30 | watcher log: a `WAKE-FAILED` for "L: Prishch", "No agent named 'Prishch' is reachable" after one resend, 3 min after a send to the same lead was taken; idle or busy not checked | ClaudeDevKit, retro
- Re-check: `grep -h 'WAKE-FAILED' ~/.claude/<watcher plugin>/logs/servers.log*` | safe
- Status: checked (2026-12-19)
- History: until 2026-12-15 the entry held only the 2026-12-07..10 count, where L: Zhratva had no failure (26/0).

### `SendMessage` over the local pipe fails with ENOINBOX when no session registered an inbox
- What happens: `SendMessage` to a pipe address can fail with "Failed to send to uds:\\.\pipe\LOCAL\cc-msg-<id>: No running session has registered an inbox at \\.\pipe\LOCAL\cc-msg-<id> (ENOINBOX: no-key) - refusing to send to an unvouched pipe - the peer process may have restarted, so this socket path is stale. Call ListAgents to get the current address." The send is refused and not queued. In one case the same pipe address had taken a message 10 h earlier, and a send to the target's name ("L: Zhratva") 3 s after the failure was delivered.
- Workaround: send by the target's exact session name, or take the current address from `ListAgents`.
- App: `SendMessage` tool, Windows | Claude Code: 2.1.337
- Seen: 2026-11-27 | error text in the retro scan of 2026-11-27 | session not named; 2026-12-08 | error text, the earlier delivered send and the delivered resend by name, transcript results | Zhratva, «Discuss: Вхід без пароля на тестовому» (311854a1)
- Seen: 2026-12-17/18 | error text "... (ENOINBOX: no-key) - refusing to s..." | Zhratva, a Manager session
- Seen: 2027-01-01 (day of the hand-over; day and version of the call not given, may repeat an earlier sighting) | error text "... (ENOINBOX: no-key) - refusing to s..." | retro scan, session logs, project not given
- Re-check: none cheap | owner-only
- Status: checked (2026-12-08)

### A message between sessions in different permission modes may be held
- What happens: Earlier sightings: a session held a message from a session in another permission mode for the owner's approval (the message may expire). The measurement of 2026-11-21 shows delivery across modes works from manual and acceptEdits to auto, and between two bypassPermissions sessions; "a held message was the earlier trouble of mixed modes". It may depend on the sender (a session's own `SendMessage` against the `-p` sender).
- Workaround: sessions in one permission mode (see `plugins/dev-kit/skills/project-lead/SKILL.md`, "Start a Manager").
- App: `SendMessage` tool | Claude Code: unknown
- Seen: 2026-11-21 | measured with the `-p` sender | ClaudeDevKit, `docs/findings/idle-wake-cost.md`
- Re-check: send between two throwaway sessions in different modes, with a session's own `SendMessage` | owner-only
- Status: doubtful
- History: 2026-11-19 (Zhratva) and 2026-11-20 (two projects): held for approval, seen live.

### A bypassPermissions sender's message to a Remote Control server's session is held; a default-mode sender's is taken
- What happens: The session of a Remote Control server started with `claude remote-control --permission-mode bypassPermissions` runs in auto mode (its transcript records permissionMode "auto"; its process line has no `--permission-mode`). A cross-session message from a bypassPermissions sender gets "[Cross-session delivery notice] ... held by that session ... NOT delivered" and never becomes a turn. A message from a default-mode sender (a one-shot `claude -p --permission-mode default` calling `SendMessage`) is taken at once, within seconds.
- Workaround: send to the server's session in default mode (`watch-servers.ps1` of the watcher, the wake mode for PC Service).
- App: `SendMessage` tool, Remote Control | Claude Code: 2.1.330
- Seen: 2026-11-23 | live test (the hold notice from a bypassPermissions send; a default-mode send taken) | ClaudeDevKit, PC Service session (then Pult)
- Re-check: send to PC Service's session once from a bypassPermissions session and once from a one-shot default-mode `claude -p`, read the notice or PC Service's transcript | owner-only
- Status: checked
- History: the entry above holds the mixed-mode sightings of 2026-11-19 to 2026-11-21; this bypass-to-auto case is not among them.

### The owner's message in a lead's chat during a restart is not lost
- What happens: A message the owner types into a lead's chat during a restart is not lost; it is answered after the restart.
- Workaround: none needed.
- App: desktop app, phone app | Claude Code: unknown
- Seen: 2026-11-23 | owner checked himself, not re-seen | ClaudeDevKit, the plan restart-notice (deleted, in commit 4856803)
- Re-check: type a message in a lead's chat during its restart | owner-only
- Status: doubtful

### `notify_when_idle` wakes the lead on every idle notice
- What happens: With `notify_when_idle` for a Manager, every idle notice woke the lead, and the host forced a visible reply each time.
- Workaround: leave `notify_when_idle` off; the lead is woken by a report, an owner message or an event message instead (see `plugins/dev-kit/skills/project-lead/SKILL.md`, "Wake-up").
- App: background sessions | Claude Code: unknown
- Seen: 2026-11-15 | seen in Zhratva | Zhratva
- Re-check: none cheap | owner-only
- Status: doubtful

### A Manager's text in its own chat never reaches the Lead
- What happens: A session's text in its own chat never reaches another session. Seen live: without a `SendMessage` to the lead's session name, both Managers wrote only in their own chat and the lead waited forever.
- Workaround: a report goes through the `SendMessage` tool to the lead's session name.
- App: `SendMessage` tool | Claude Code: unknown
- Seen: date not stated | seen live | project-lead skill
- Re-check: none cheap | owner-only
- Status: checked

### Two sessions can share one name during a refresh
- What happens: Two sessions can share one name: for a while during a refresh, or when two running sessions were given the same name (two projects' migration sessions). A send to the bare name then fails with "2 agents are named '<name>'. Re-send with the ref of the one you mean:" and lists each as '<name> [ref]'; a send to '<name> [ref]' is delivered. The list does not say which project each one belongs to.
- Workaround: message the wanted one as '<name> [ref]', with the ref from the error or `ListAgents`.
- App: `SendMessage` tool | Claude Code: unknown
- Seen: date not stated | check not stated | project-lead skill; 2026-12-07 | error text and a delivered resend, transcript result | Prishch, L: Prishch (e511fb07)
- Re-check: none cheap | owner-only
- Status: checked

### The host forces a visible reply on some wake-ups, and an empty turn is not accepted
- What happens: The host demands a visible reply on some wake-ups. A turn forced to answer with nothing got filler text from the lead ("No response requested."). Claude Code does not accept an empty turn: after a turn that ends with thinking only it resends the last message with the nudge "[Your previous response had no visible output. Please continue and produce a user-visible response.]" in a system-reminder (cache cost: see "A thinking-only turn is retried at once, and the retry misses the cache entry that turn just wrote when the input ended in plain text"). A turn with tool calls can end with no text.
- Workaround: a reply with the short current state is accepted (see `plugins/dev-kit/skills/project-lead/SKILL.md`, "Message templates").
- App: background sessions | Claude Code: unknown
- Seen: 2026-11-19 | seen in Zhratva; owner's screenshot of repeated messages 2026-11-22 | Zhratva
- Re-check: none cheap | owner-only
- Status: doubtful

## Headless claude -p

### `CLAUDE_CODE_AUTO_COMPACT_WINDOW` in the environment wins over `modelSettings.<model>.autoCompactWindow`
- What happens: The env variable `CLAUDE_CODE_AUTO_COMPACT_WINDOW` wins over `modelSettings.<model>.autoCompactWindow` in `settings.json`. With 40000 a `claude -p --model haiku` run auto-compacted twice in one turn (trigger `auto`). It also works inside a `--sdk-url` Remote Control session: compact_boundary entries with trigger `auto` at 125160, 101448 and 89826 tokens (PC Service, window 100000). A value under 100000 is raised to it: with 60000 Claude Code 2.1.358 printed "reads as 60,000 tokens, so Claude Code treats it as the 100k minimum", so the 40000 runs above are not evidence that a window below 100000 takes effect.
- Workaround: none needed; set the env variable to cap a session's context (PC Service's server does, see "A message a Remote Control server session schedules into itself with `send_later` arrives as plain text, not as a command").
- App: headless `claude -p`, `claude` CLI, Remote Control server session | Claude Code: 2.1.358
- Seen: 2026-12-14 | live test, two auto compactions in one turn | ClaudeDevKit, the plan pc-service-idle-move (deleted, in commit 444c8940) "Route search 2"
- Seen: 2026-12-18 (2.1.352) | transcript compact_boundary entries (lines 1260-1397) | `remote-control` server session, transcript 7966c247-5da3-505e-9f88-279448e31671
- Seen: 2026-12-25 (2.1.358) | live test, the printed message for 60000 | ClaudeDevKit, the plan retro-defects (deleted, in commit 498ed1f7)
- Re-check: `CLAUDE_CODE_AUTO_COMPACT_WINDOW=100000 claude -p --model haiku` with a long task, read the transcript for compact entries with trigger `auto` (starts a session) | owner-only
- Status: checked

### A one-shot `claude -p` delivers a message into a running session
- What happens: `claude -p --no-session-persistence --model haiku --safe-mode ... --tools SendMessage` delivers a message into a running session in 1-3 s, costs about 0.0008 USD (about 0.016 USD with plugins loaded), needs no approval, delivers to a busy target (absorbed into its running turn, see "A message to a busy session is absorbed..."), and answers `failed: ...` with exit 0 when the target is missing.
- Workaround: none needed; `Send-Wake` of the watcher uses it (prompt on stdin, `--output-format json`, the `result` says sent or failed).
- App: headless `claude -p` | Claude Code: unknown
- Seen: 2026-11-20 | measured in the watcher design test | ClaudeDevKit, `docs/findings/idle-wake-cost.md`
- Re-check: send a `-p` message to a throwaway session | owner-only
- Status: checked

### `claude -p --output-format json` keeps earlier turns' answers in `earlier_results`
- What happens: From 2.1.353, when background work starts another turn, the JSON output holds the answers of earlier turns in `earlier_results`. The same release fixed `structured_output` missing with `--json-schema` when background work or another session's message started a later turn, and an empty result when a reply switched to a fallback model partway.
- Workaround: none needed.
- App: headless `claude -p` | Claude Code: 2.1.353
- Seen: 2026-12-19 | official changelog, not tried | https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md, `docs/claude-news/claude-code-changelog.md`
- Re-check: run a `claude -p` whose background command ends after the first answer, read the JSON (starts a session) | owner-only
- Status: checked

### Claude Code 2.1.354 fixed `claude -p` faults with background work
- What happens: Per the changelog, 2.1.354 fixed: `claude -p` exiting before a background subagent reported back; stopping background subagents and workflows after 10 minutes while a scheduled wakeup kept the run open; staying open after background work and ending on a second answer; printing no reply when stopped while waiting; exiting 1 with "No messages returned from query" after a late usage-limit update; `--json-schema` reporting success when the content filter stopped the reply, or returning no structured output with an `--agent` that has a `tools` list.
- Workaround: none needed.
- App: headless `claude -p` | Claude Code: 2.1.354
- Seen: 2026-12-23 | official changelog, not tried | https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md, `docs/claude-news/claude-code-changelog.md`
- Re-check: none cheap (starts a session) | owner-only
- Status: checked (2026-12-23)

### A headless `claude -p` bills `ANTHROPIC_API_KEY` if it is set
- What happens: A headless `claude -p` bills the key in `ANTHROPIC_API_KEY` if it is set, with no log line. Without it, `claude -p` runs on the subscription.
- Workaround: leave `ANTHROPIC_API_KEY` unset in the environment of the `claude` process; a key for our own API calls goes under another name (`DEV_KIT_API_KEY`, read by the paid-api slot's command).
- App: headless `claude -p` | Claude Code: unknown
- Seen: 2026-11-21 | owner's statement, not re-seen | ClaudeDevKit, API spend log
- Re-check: none cheap (a paid call) | owner-only
- Status: doubtful

### `claude -p` and background sessions have no in-app browser; a design plugin's headless server's tools load with `--plugin-dir`
- What happens: `claude -p` (like `claude --bg`) has no in-app browser tools. A design plugin's headless MCP server's tools appear as `mcp__plugin_<design plugin>_headless__browser_*` with `--plugin-dir`; navigate, click, snapshot and screenshot work, and a phone-window shot is full size (375x812). The server also starts in desktop sessions with that design plugin enabled, and its tools load deferred (a small cost).
- Workaround: none needed.
- App: headless `claude -p`, MCP | Claude Code: unknown
- Seen: 2026-11-23 | live test in `claude -p --plugin-dir` | ClaudeDevKit, the plan bg-browser-checks (deleted, in commit 4856803)
- Re-check: `claude -p --plugin-dir <design plugin>` and list the tools (starts a session) | owner-only
- Status: checked

### Headless MCP browser: dialogs stay open; a screenshot with a filename returns no image and lands in the output folder
- What happens: Native dialogs are not dismissed by themselves. Screenshots are full size at any width (`@playwright/mcp@0.0.84`, started with `--output-dir ${TEMP}/<design plugin>-headless`, see the plugin's `.mcp.json`). `browser_take_screenshot` with no `filename` returns text, an inline image block and text; the result's link gives the PNG under `%TEMP%/<design plugin>-headless`. With a bare `filename` (e.g. `n2-B-onboarding-first.png`) it returns only text with the link and no image block, and the file lands under `%TEMP%/<design plugin>-headless`, not in the session's working folder. With a `filename` path outside the server's roots (e.g. `C:/Users/korov/.claude/jobs/.../shots/`) it fails: "File access denied ... outside allowed roots".
- Workaround: `browser_handle_dialog` closes a dialog; call the screenshot with no `filename` to get the picture in the result, and take the PNG path from the result's link; the agent briefs: see `browser-checks.md` of a design plugin (the show-idea slot's), "Two browsers".
- App: headless `claude -p`, MCP | Claude Code: unknown
- Seen: 2026-12-05 | transcript read (tool_use toolu_016EtyotrLuFaWduNCysGyGp without filename vs toolu_01UcPRVoVqwCtYd7wvws4Xnc with filename) | Zhratva, session 96f48c2c, subagent agent-a70aa3209b66d4e06
- Re-check: `claude -p --plugin-dir <design plugin>`, open a page with `alert()`, take a screenshot with and without `filename` (starts a session) | owner-only
- Status: checked
- History: 2026-11-23, live test in `claude -p --plugin-dir` (ClaudeDevKit): a screenshot `filename` was written into the session's working folder; with the current `.mcp.json` (`--output-dir`) this did not happen on 2026-12-05. Dialogs staying open was not re-seen.

### A narrow headless browser window has no phone emulation
- What happens: A narrow window of the headless MCP browser has no touch and no phone user-agent emulation. This is asserted in a design plugin's notes, not shown as tested.
- Workaround: none.
- App: headless `claude -p`, MCP | Claude Code: unknown
- Seen: 2026-11-23 | not shown as tested | ClaudeDevKit, `browser-checks.md` of a design plugin (the show-idea slot's)
- Re-check: read `navigator.userAgent` and touch support in a 375 px window of the headless browser (needs a session with the browser tools) | owner-only
- Status: doubtful

## Plugins, hooks and MCP

### Plugins load in place from the repo folder; the shown version only records the install
- What happens: Plugins load in place from the repo folder (`claude plugin list --json` shows `readFromFolder` and `folderVersion`). The `version` the list and `installed_plugins.json` show only records the install and may lag.
- Workaround: none.
- App: plugins | Claude Code: 2.1.351
- Seen: 2026-12-17 (2.1.351) | `claude plugin list --json`: the dev-kit installs (all `enabled: false` from the worktree) show `version` 0.1.1 to 0.1.43 with `readFromFolder` the repo and no `folderVersion` (the repo holds 0.1.270); the enabled agent-kit shows `version` 0.1.3 with `folderVersion` 0.2.21 | ClaudeDevKit, retro
- Seen: 2026-12-16 | `claude plugin list --json`: dev-kit installs show `version` from 0.1.1 to 0.1.43 with `folderVersion` 0.1.264 | ClaudeDevKit, retro
- Seen: 2026-12-15 | `claude plugin list --json`: dev-kit installs show `version` from 0.1.1 to 0.1.43 with `folderVersion` 0.1.259 | ClaudeDevKit, retro
- Seen: 2026-12-13 | `claude plugin list --json`: dev-kit installs show `version` 0.1.10 or 0.1.1 with `folderVersion` 0.1.241 | ClaudeDevKit, retro
- Seen: date not stated | check not stated | ClaudeDevKit README; 2026-12-10 | `claude plugin list --json`: dev-kit installs show `version` 0.1.10 or 0.1.1 with `readFromFolder` the repo and `folderVersion` 0.1.218 | ClaudeDevKit, retro
- Seen: 2026-12-18 (2.1.352) | `claude plugin list --json`: dev-kit installs show `version` 0.1.10 or 0.1.1 with `folderVersion` 0.1.278; agent-kit 0.1.3 with `folderVersion` 0.2.25 | ClaudeDevKit, retro
- Seen: 2026-12-19 (2.1.353) | `claude plugin list --json`: dev-kit installs show `version` 0.1.1 to 0.1.43 with `folderVersion` 0.1.309; agent-kit 0.1.3 with `folderVersion` 0.2.41 | ClaudeDevKit, retro
- Seen: 2026-12-23 (2.1.357) | `claude plugin list --json`: dev-kit installs show `version` 0.1.1 to 0.1.43 with `folderVersion` 0.1.313; agent-kit 0.1.3 with `folderVersion` 0.2.42 | ClaudeDevKit, retro
- Seen: 2026-12-25 (2.1.358) | `claude plugin list --json`: dev-kit installs show `version` 0.1.1 to 0.1.43 with `folderVersion` 0.1.353; agent-kit 0.1.3 with `folderVersion` 0.2.60 | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | `claude plugin list --json`: dev-kit installs show `version` 0.1.1 to 0.1.43 with `folderVersion` 0.1.371; agent-kit 0.1.3 with `folderVersion` 0.2.69 | ClaudeDevKit, retro
- Re-check: `claude plugin list --json` | safe
- Status: checked (2026-12-30)

### A plugin installed only for a project gives no agent types to a session in a folder outside it
- What happens: A session whose folder is outside the projects a plugin is installed for does not get that plugin's agent types. The Agent tool answers "Agent type 'dev-kit:records-reader' not found. Available agents: claude, Explore, general-purpose, other-repo-editor, Plan, rules-kit:approver, ..." and the list holds only built-in agents and those of user-scope plugins. Case: a background job with cwd `~/.claude/jobs/<id>/tmp`; dev-kit is installed with project scope only (`claude plugin list --json`), rules-kit and spend-kit at user scope.
- Workaround: none needed for a user-scope plugin's agents; a project-scope one is launched from a session inside that project.
- App: plugins, subagents, background sessions | Claude Code: 2.1.353
- Seen: 2026-12-19 | error text read from the transcript; the plugin scopes read on 2026-12-23 | session 64e7a03e
- Re-check: `claude plugin list --json` for the scope, and the error text in a session outside the project (starts a session) | owner-only
- Status: checked (2026-12-23)

### A running session sees a new agent or skill only after `/reload-plugins`
- What happens: A session that was already running sees a new or edited agent or skill only after `/reload-plugins`, and the desktop app too. A session gets agent types only at its start, so one older than a plugin update may lack a newer type. A new session needs no `claude plugin update`.
- Workaround: run `/reload-plugins`, or start a new session.
- App: plugins, desktop app | Claude Code: unknown
- Seen: 2026-11-15 | seen (an older session lacked a newer agent type) | Zhratva
- Re-check: add a throwaway agent file, check a running session's agent list before and after `/reload-plugins` | owner-only
- Status: doubtful

### Plugin install rewrites `.claude/settings.json`
- What happens: A plugin install rewrites `.claude/settings.json`; existing hook fields (for example `onFailure`) may not survive.
- Workaround: re-check the hooks after an install.
- App: plugins | Claude Code: unknown
- Seen: date not stated | check not stated | ClaudeDevKit README
- Re-check: install a plugin in a throwaway project with a hook field, diff the file (changes the owner's installed plugins) | owner-only
- Status: doubtful

### Some safety settings in the user settings win over a project's `.claude/settings.json`
- What happens: From 2.1.353 `disableAllHooks`, `disableSkillShellExecution` and `"skipWebFetchPreflight": false` in the user settings win over a project's `.claude/settings.json`, but not over `settings.local.json`.
- Workaround: none needed.
- App: settings, hooks, skills | Claude Code: 2.1.353
- Seen: 2026-12-19 | official changelog, not tried | https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md, `docs/claude-news/claude-code-changelog.md`
- Re-check: in a throwaway project set one of them against the user settings (starts a session) | owner-only
- Status: checked

### Claude Code replaces `$1` and `$ARGUMENTS` in a skill or agent body
- What happens: Claude Code replaces `$1`, `$ARGUMENTS` and the like in a skill or agent body with the call's arguments ("past $1" read "past plugin").
- Workaround: write money as `1 USD`.
- App: skills, agents | Claude Code: unknown
- Seen: date not stated | seen | ClaudeDevKit, `tools/lint.py`
- Re-check: call a throwaway skill that contains "$1" and read what the session sees | owner-only
- Status: checked

### The Skill tool answers "already loaded" for a skill already read
- What happens: The Skill tool only answers "already loaded" for a skill that was already read; it does not show the new text.
- Workaround: `Read` the `SKILL.md` to see new text.
- App: Skill tool | Claude Code: unknown
- Seen: date not stated | check not stated | project-lead skill
- Re-check: edit a loaded skill, call the Skill tool again (the keeper has no Skill tool) | owner-only
- Status: doubtful

### A `UserPromptSubmit` hook's `sessionTitle` renames the session locally, not the app title
- What happens: A `UserPromptSubmit` hook that returns `hookSpecificOutput.sessionTitle` renames the session locally (`state.json` `name` and `respawnFlags` `--name`); the app title stays as it was. Its payload holds the current name in `session_title` (so does the `SessionStart` payload; the `Stop` payload does not, and `sessionTitle` returned from a `Stop` hook changed nothing). Returned at the very prompt that wakes a session, it does not prevent the takeover of the app title (see "A woken session takes the app's title as its own name").
- Workaround: none needed; to change the app title use PUT (see "The app's session title is set once, at the first Remote Control connect").
- App: hooks, background sessions | Claude Code: 2.1.352
- Seen: 2026-12-18 | live tests, throwaway `claude --bg` sessions (haiku), `state.json` read | ClaudeDevKit, `plans/talk-title-unknown.md`
- Re-check: a throwaway session with a `UserPromptSubmit` hook returning `sessionTitle`, read `state.json` `name` (starts a session) | owner-only
- Status: checked (2026-12-18)

### A `UserPromptSubmit` hook note reaches a session only at the owner's next message
- What happens: The note of a `UserPromptSubmit` hook reaches a session only at the owner's next message to it, so a session that was already idle may never get it. The hook itself also runs on a timer's prompt and on a cross-session message (see "A `UserPromptSubmit` hook can block a timer's turn"), so "only the owner's message" may not hold; whether a note (`additionalContext`) reaches the model on those turns was not checked.
- Workaround: none; named a known limit.
- App: hooks | Claude Code: unknown
- Seen: date not stated | check not stated | project-lead skill
- Re-check: none cheap | owner-only
- Status: doubtful

### A `UserPromptSubmit` hook can block a timer's turn
- What happens: The prompt of a `CronCreate` timer passes the `UserPromptSubmit` hook with no mark of its own. The transcript already holds a `scheduled_task_fire` line with the same prompt just before it, cut at 200 characters (seen 2026-12-26, 2.1.358, L: Job). `{"decision":"block"}` from the hook stops the turn with no model call. A cross-session message passes the same hook and is blocked the same way. A blocked prompt costs no model call (no assistant line follows), and the transcript gets only a `system`/`informational` line "UserPromptSubmit operation blocked by hook:\n<reason>" with `promptSubmitEnding.promptKept: false`. The text of another session's message still stands in the `queue-operation` enqueue line, and the hook's input holds it whole. The session stays idle and takes the next message. Not checked: a `ScheduleWakeup` turn.
- Workaround: to tell a timer's prompt from others, look for the `scheduled_task_fire` line with the same prompt (its first 200 characters) at the end of the transcript (`plugins/dev-kit/hooks/autostart-gate.py`).
- App: hooks, background sessions, Windows | Claude Code: 2.1.357
- Seen: 2026-12-23 | live test, a throwaway haiku background session | ClaudeDevKit, automatic-switch
- Seen: 2026-12-24 (2.1.357) | live tests, throwaway haiku `claude --bg` sessions, transcript read | ClaudeDevKit, «M: Пауза після компакту» (`plans/compact-waits-for-owner.md`)
- Re-check: a throwaway background session with a blocking `UserPromptSubmit` hook, a `CronCreate` timer and a message from another session, read the transcript (starts a session) | owner-only
- Status: checked (2026-12-24)

### `/clear` as a resume prompt skips the `UserPromptSubmit` hook; a skill's slash command passes it
- What happens: `/clear` given as the prompt of `claude --bg --resume <id>` does not pass the `UserPromptSubmit` hook. A skill's slash command given as the resume prompt does: the hook's input holds the raw text `/skill args`, and the hook's `additionalContext` reaches that same turn.
- Workaround: none.
- App: hooks, background sessions | Claude Code: 2.1.357
- Seen: 2026-12-24 | live tests, throwaway haiku `claude --bg` sessions | ClaudeDevKit, «M: Пауза після компакту» (`plans/compact-waits-for-owner.md`)
- Re-check: a throwaway background session with a logging `UserPromptSubmit` hook, resume once with `/clear` and once with a skill's slash command (starts a session) | owner-only
- Status: checked (2026-12-24)

### A `SessionStart` hook of a user-scope plugin runs in every session on the machine
- What happens: A plugin enabled at user scope runs its `SessionStart` hook in every session on the machine. A resumed session runs it again at the resume (`claude -p --resume` fired it with source `resume`, 2026-12-11). The owner's report says a long-lived resumed session (PC Service resumes the same conversation for days) gets the hook's output only at its start; the probe does not show which holds in the app.
- Workaround: the PC Service rules hook (pc-kit `hub-rules.py`) speaks only in a session whose folder is the home folder; under the PC Service server only the session kept in `~/.claude/pc-kit/service-session.json` gets the rules, not one opened with «+» on the phone.
- App: hooks | Claude Code: 2.1.341 (probe)
- Seen: 2026-11-16 | owner's report, not re-seen | ClaudeDevKit, watcher; 2026-12-11 | live test: headless `claude -p --resume` in a throwaway plugin, the hook fired again | ClaudeDevKit, the plan discuss-rules-plugin (deleted, in commit 444c8940), «Build log» (a)
- Re-check: start a throwaway session in another folder and read what the hook printed | owner-only
- Status: doubtful
- History: until 2026-12-11 the entry read only "A long-lived resumed session gets the hook's output only at its start", with no check.

### After `/compact` a `SessionStart` hook's `additionalContext` is lost unless the hook prints it again
- What happens: After `/compact` the `additionalContext` of a `SessionStart` hook is lost from the session, unless the hook prints it again. `SessionStart` fires again with source `compact` after `/compact` (also when a subagent auto-compacts, see "A `SessionStart` hook's `additionalContext` reaches a subagent only after the subagent compacts; a `SubagentStart` hook's reaches it at its start"), and with source `resume` on `claude -p --resume`. A resume keeps the old `additionalContext` text (the first request after a resume still carried it); only a compaction loses it.
- Workaround: print the context again on source `compact`, so the session keeps it after a `/compact`. On source `resume` the old text is kept, so printing there only repeats it (unless a compaction came after the last print).
- App: hooks, `claude` CLI | Claude Code: 2.1.341
- Seen: 2026-12-11 | live test: headless `claude -p --plugin-dir` with a throwaway plugin, `/compact` in the prompt, model haiku | ClaudeDevKit, the plan discuss-rules-plugin (deleted, in commit 444c8940), «Build log» (a)
- Seen: 2026-12-18 | read two resumed transcripts: the first request after a resume still carried the old `additionalContext` text, so a resume keeps it | Manager of agent-kit, `git show 444c8940:plans/retro-tasks-agent-kit.md`, "resume-reprints-rules"
- Re-check: `claude -p --plugin-dir <throwaway plugin>` with a `SessionStart` hook printing a marker, then `/compact`, then ask for the marker (starts a session) | owner-only
- Status: checked (2026-12-18)

### The status line JSON holds the subscription limits
- What happens: For subscribers the status line JSON holds `rate_limits.seven_day.used_percentage` and `resets_at` (and `five_hour`). Claude Code runs the status line script on each turn. Without `rate_limits` (API login, old version) nothing is given.
- Workaround: none.
- App: status line | Claude Code: 2.1.351
- Seen: date not stated | read in the Claude Code 2.1.330 bundle; re-check 2026-12-13 (2.1.346), 2026-12-15 (2.1.347) and 2026-12-16 (2.1.348): `usage-log.jsonl` still gets new lines (last 2026-12-16 15:11Z) with `week_pct`, `week_resets` and `five_hour_pct`; 2026-12-17 (2.1.351): last line 11:46Z, also `five_hour_resets` | ClaudeDevKit, `statusline.py` of the paid-api slot's plugin
- Seen: 2026-12-18 (2.1.352) | `usage-log.jsonl` last line 08:03Z with `week_pct`, `week_resets`, `five_hour_pct`, `five_hour_resets` | ClaudeDevKit, retro
- Seen: 2026-12-19 (2.1.353) | `usage-log.jsonl` last line 17:47Z with `week_pct`, `week_resets`, `five_hour_pct`, `five_hour_resets` | ClaudeDevKit, retro
- Seen: 2026-12-23 (2.1.357) | `usage-log.jsonl` last line 15:03Z with `week_pct`, `week_resets`, `five_hour_pct`, `five_hour_resets` | ClaudeDevKit, retro
- Seen: 2026-12-25 (2.1.358) | `usage-log.jsonl` last line 01:20Z with `week_pct`, `week_resets`, `five_hour_pct`, `five_hour_resets` | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | `usage-log.jsonl` last line 15:06Z with the same four fields | ClaudeDevKit, retro
- Re-check: pipe a sample JSON to the paid-api slot's statusline command, or read `~/.claude/<paid-api plugin>/usage-log.jsonl` | safe
- Status: checked

### A subagent's first Chrome call in a headless auto-mode run is refused unless the brief says the owner approved
- What happens: A subagent that uses the claude-in-chrome tools, launched in a headless `claude -p --chrome` run in auto mode, had its first Chrome call refused by the permission check ("Unauthorized Access") until its brief stated that the owner approved the check.
- Workaround: the brief states the owner's approval and the read-only scope (see the paid-api slot's skill, its API credit check).
- App: headless `claude -p --chrome`, claude-in-chrome tools, subagents | Claude Code: unknown
- Seen: 2026-11-29 | live run, refusal text | ClaudeDevKit, «M: Перевірка кредиту через помічника», the plan credit-helper, "Result" (deleted, in commit 4856803)
- Re-check: `claude -p --chrome` in auto mode, a subagent with a read-only Chrome call, once with and once without the approval sentence (starts a session) | owner-only
- Status: doubtful

### The Chrome extension blocks a `javascript_tool` script that returns a page address with a query string
- What happens: The claude-in-chrome extension blocks a `javascript_tool` script whose result is the page address (URL) with a query string.
- Workaround: return only the data, not the URL (see the `console-reader` agent of the paid-api slot's plugin).
- App: claude-in-chrome extension, `javascript_tool` | Claude Code: unknown
- Seen: 2026-11-29 | live run, the block seen | ClaudeDevKit, «M: Перевірка кредиту через помічника», the plan credit-helper, "Result" (deleted, in commit 4856803)
- Re-check: `javascript_tool` on a page with a query string, return `location.href` (needs Chrome and the owner's sign-ins) | owner-only
- Status: doubtful

### A PreToolUse hook's `updatedInput` rewrites a Bash or PowerShell command, and the permission check still runs on the result
- What happens: A PreToolUse hook's `hookSpecificOutput.updatedInput` (the whole tool_input with the change) is applied to Bash and PowerShell calls: `echo MARKAAA` printed MARKBBB in all four runs (each tool, with `permissionDecision: "allow"` and with none). With no `permissionDecision` the rewritten call still goes through the session's permission check: `mkdir MARKAAA` in a scratch folder under %TEMP% without `--allowedTools` was refused (folder not made); with `permissionDecision: "allow"` the same call ran with no prompt and made MARKBBB. In a folder under ~/.claude both variants were refused as a "sensitive file" edit, so `allow` does not skip that check.
- Workaround: to fix a command without loosening the owner's permission prompts, return `updatedInput` with no `permissionDecision`. Used by `plugins/agent-kit/hooks/windows-traps.py` (dev-kit 0.1.170, in agent-kit since 0.1.0).
- App: hooks, Bash and PowerShell tools | Claude Code: 2.1.335
- Seen: 2026-12-03 | live test: `claude -p --model haiku --permission-mode default --settings <file>`, a test PreToolUse hook on matcher `Bash|PowerShell` rewriting `MARKAAA` to `MARKBBB` | ClaudeDevKit, python-utf8-auto
- Re-check: the same probe (`claude -p` on the subscription, starts a session) | owner-only
- Status: checked

### A PreToolUse hook's `updatedInput` also swaps the `files` of a `SendUserFile` call
- What happens: In a real background session with the hook `plugins/agent-kit/hooks/picture-caption.py` loaded from project-local settings (PreToolUse on `SendUserFile`), a send with no caption was refused with the hook's own reason; a send with a caption delivered the hook's stamped temp copy (the delivered path was the hook's temp file, the image had a white strip on top). How it shows on the phone: untested.
- Workaround: none needed; to change what `SendUserFile` sends, return `updatedInput` with the new `files`.
- App: hooks, `SendUserFile` tool, background sessions | Claude Code: unknown
- Seen: 2026-12-16 | live test in a real background session, tool result and delivered path read | ClaudeDevKit, task session for picture captions
- Re-check: send one captioned PNG through the hook and read the delivered path in the tool result (starts no session of its own, but needs a session with the hook loaded) | owner-only
- Status: checked (2026-12-16)

### A hook's `SessionStart` `additionalContext` over about 10,000 characters is replaced by a preview
- What happens: A `SessionStart` hook's `additionalContext` of 9,000 characters reaches the model whole, and so does one of 9,592 characters of mostly Cyrillic text (so the limit is not 10,000 bytes). One of 10,500 or 30,000 characters is replaced by a preview of about 2 KB, and the full text is saved to a file that the model must read with a tool. Three separate hook commands of one event, each of 9,000 characters, all arrive whole: the limit is per hook command.
- Workaround: split long context across several hook commands, each under 10,000 characters (the agent-kit session-line slots).
- App: hooks, `claude` CLI, headless `claude -p --plugin-dir` | Claude Code: 2.1.358
- Seen: 2026-12-12 (2.1.341) | live test: headless `claude -p --plugin-dir` with haiku, hooks of 9,000, 10,500 and 30,000 characters, and three hook commands of 9,000 characters | ClaudeDevKit, agent-kit session-line; 2026-12-31 (2.1.358) | live test: headless `claude -p --model haiku --tools "" --plugin-dir` with a throwaway plugin, 9,592 characters of mostly Cyrillic text with a marker word at the very end, given back with no tools | ClaudeDevKit, a Manager session
- Re-check: a throwaway plugin whose `SessionStart` hook prints a 10,500-character marked text, then a headless `claude -p --plugin-dir` session asked to quote the marked text (starts a session) | owner-only
- Status: checked (2026-12-31)

### A running session keeps its plugins' hook paths; a missing hook file blocks tool calls
- What happens: A running session keeps the hook command paths of its loaded plugins (pointing into the main checkout) until restart or `/reload-plugins`. If a merge moves or deletes such a hook file, the hook command exits 2 and blocks every matching tool call (Bash, PowerShell, Write for a PreToolUse hook) in every running session.
- Workaround: keep the old path working (a stub at the old path that exits 0 or forwards to the new file) until every session restarted.
- App: hooks, plugins | Claude Code: unknown
- Seen: 2026-12-05 | seen (merge of `plugins/pult` -> the watcher's plugin folder; `plugins/pult/hooks/owner-scripts.py` gone, every Bash/PowerShell/Write call blocked until the file was copied back by hand) | ClaudeDevKit
- Re-check: none cheap | owner-only
- Status: checked

### A `MessageDisplay` hook's replacement shows in `claude logs`, but not in the desktop app
- What happens: In a `claude --bg` session a `MessageDisplay` hook (`hookSpecificOutput.displayContent`) fires also for texts between tool calls, and its replacement shows in `claude logs` (terminal). The desktop app (Remote Control) shows the original text, both for an empty replacement and for another text. Seen in one haiku session. The phone app was not looked at.
- Workaround: none found.
- App: hooks, desktop app, Remote Control, background sessions | Claude Code: 2.1.358
- Seen: 2026-12-29 | live test | ClaudeDevKit, «Discuss: Накопичені дефекти» (`plans/collected-defects.md`)
- Re-check: a throwaway `claude --bg` session with a `MessageDisplay` hook, compare `claude logs` with the desktop app (starts a session) | owner-only
- Status: checked (2026-12-29)

## Subagents and models

### Built-in agent types load every session tool
- What happens: The built-in types (`general-purpose`, `Explore`, no type) load every session tool: about 67K tokens of cold start against 15-25K for dev-kit's narrow agent types.
- Workaround: use dev-kit's narrow agent types.
- App: subagents | Claude Code: unknown
- Seen: date not stated | figures, check not stated | project-lead skill, manager skill
- Re-check: start each type and read the first `usage` line of its transcript (starts subagents) | owner-only
- Status: doubtful

### A subagent can start another subagent
- What happens: A subagent with the Agent tool can start a subagent of its own: an `other-repo-editor` subagent started a reviewer subagent of another plugin, which ran (its `meta.json` holds `spawnDepth` 2 and `parentAgentId`, its own transcript exists). The 2.1.353 changelog also names "a nested subagent's report". A type without the Agent tool cannot. Not checked: depth 3 or more.
- Workaround: none needed; for a subagent type without the Agent tool the caller launches every agent of a chain.
- App: subagents | Claude Code: 2.1.351
- Seen: 2026-12-17 (2.1.351) | read of the two subagents' `meta.json` and transcripts (seen on 2026-12-19) | Zhratva, session 2476533a
- Seen: 2026-12-23 (2.1.357) | one subagent `meta.json` with `spawnDepth` 2 still on disk (a read of the record, not a new run) | ClaudeDevKit, retro
- Seen: 2026-12-25 (2.1.358) | one subagent `meta.json` with `spawnDepth` 2 still on disk (a read of the record, not a new run) | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | two subagent `meta.json` files with `spawnDepth` 2 on disk (a read of the record, not a new run) | ClaudeDevKit, retro
- Re-check: `grep -l '"spawnDepth":2' ~/.claude/projects/*/*/subagents/agent-*.meta.json` | safe
- Status: checked (2026-12-30)
- History: until 2026-12-19 "A subagent cannot start other subagents" (manager skill, check not stated), status doubtful.

### In fork mode a subagent starts in the background even with `run_in_background: false`
- What happens: In CLI sessions (`entrypoint` `cli`, our background sessions among them) an `Agent` call with `run_in_background` set to false (recorded in the transcript as the string "false") still answers "Async agent launched successfully" and ends with a completion notice (dev-kit `question-reader`, `reviewer`, `overlap-checker`, `investigator`, `other-repo-editor`, rules-kit `rule-reviewer`). The three calls with "false" seen to wait for the result were of type `web-fetch`. The docs say: fork mode is on by default (from 2.1.302; in an interactive terminal session from 2.1.232), and while it is on Claude cannot wait for a subagent other than `web-fetch` in interactive terminal, VS Code or desktop sessions; `claude -p` and the Agent SDK can wait. That fork mode is why the value is ignored in our background sessions (the docs do not name them) is inferred.
- Workaround: none tried. The docs name `CLAUDE_CODE_FORK_SUBAGENT` = "0" (turns fork mode off, so Claude can wait when asked).
- App: subagents, background sessions | Claude Code: 2.1.358
- Seen: 2026-12-17 to 2026-12-29 (2.1.351 to 2.1.358) | transcripts read: the calls and their results (for example 2026-12-24T17:22:22Z, `question-reader`) | Prishch, ClaudeDevKit, Job, MyPC
- Seen: 2026-12-30 | docs read, "Run subagents in foreground or background" | https://code.claude.com/docs/en/sub-agents.md
- Re-check: read that section of the docs page | safe
- Status: checked (2026-12-30)

### A subagent that ends its turn over its own background command gives its owner session an extra, interim notice
- What happens: A subagent that ends its turn while a background command of its own still runs sends its owner session a task notification at once: `<status>completed</status>`, summary `Agent "..." is waiting on its own background work`, note "This agent stopped with background work of its own still running. It may resume on its own when that work completes or reports, and the same task-id notifies again if it does; the result below may be interim." When the command ends, the subagent resumes and a second notification `Agent "..." finished` brings the result. Each interim notice is a turn of the owner session, read from its whole context (cache reads of 205,579, 324,485 and 266,934 tokens, answered "No response requested."). A subagent that waits inside its turn gives one notification only, and the background command's own completion adds no turn after the subagent's answer.
- Workaround: the subagent starts the command with `run_in_background: true`, then makes repeated foreground calls, each shorter than the host's limits (120 s default tool timeout, 180 s move to background), that watch the output file for an end mark (`unity-kit-wait`, 110 s calls, unity-kit 0.2.14).
- App: subagents, background sessions | Claude Code: 2.1.358
- Seen: 2026-12-20 to 2026-12-30 | transcripts read: 53 interim notices in 12 sessions (for example session d8c15815, subagent agent-a9e741c9c85615b94, 19:01:41 interim, 19:04:12 result; agent-a74e2444946f7018e, 03:51:20 interim) | Prishch
- Seen: 2026-12-24 | one notification with the wait done by hand (agent-ad398e54dbccf16ca) | Prishch
- Seen: 2026-12-30 (2.1.358) | live test: a `claude --bg` session (sonnet), helper `unity-kit:unity-operator` with `unity-kit-wait`, stand-in commands of 270 s and 20 s: launched 17:35:12, one notification 17:40:10 | ClaudeDevKit, unity waits
- Re-check: grep `is waiting on its own background work` in the session transcripts under `~/.claude/projects/C--Users-korov-MyRepositories-Prishch*/` (shows the interim notice; the one-notification wait needs a new session) | safe
- Status: checked (2026-12-30)

### In a subagent a foreground Bash run is moved to the background at about 180 s
- What happens: In a subagent a foreground Bash call that is still running at about 180 s is moved to the background: "Command was moved to the background (ID: ...) after running for 180s. Output is being written to: ...". It happened with a passed `timeout` far above 180 s (920000, 600000, 320000, 280000 ms), so the 180 s limit does not follow the call's `timeout`. A call with `timeout` 175000 or 200000 ms that ended sooner was not moved. This is a separate message from the one at the tool's own timeout ("Command did not complete within its 120s timeout and was moved to the background"), which was not seen in these transcripts. The subagent then has to poll the output file.
- Workaround: a command that may run over about 170 s is run by the caller, not in a subagent (see `plugins/dev-kit` coder agent, 0.1.157). Or the subagent starts it in the background and waits inside its turn with shorter foreground calls (`plugins/unity-kit` agent, 0.2.14; see "A subagent that ends its turn over its own background command gives its owner session an extra, interim notice").
- App: subagents, Bash tool | Claude Code: 2.1.332
- Seen: 2026-11-29 | error text and the `timeout` of each tool call read from three subagent transcripts (five moved calls) | ClaudeDevKit, retro per project, session 2f54fb1e, subagents af72e9b23a4d472a3, a7c79ed7afd72570e, a56852a32288f1320
- Seen: 2026-12-18 | the recorded transcripts still hold the message (a read of the record, not a new run) | ClaudeDevKit, retro
- Seen: 2026-12-19 (2.1.353) | the recorded transcript still holds the message (a read of the record, not a new run) | ClaudeDevKit, retro
- Seen: 2026-12-23 (2.1.357) | the recorded transcripts still hold the message (a read of the record, not a new run) | ClaudeDevKit, retro
- Seen: 2026-12-25 (2.1.358) | the recorded transcript still holds the message (a read of the record, not a new run) | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | subagent transcripts on disk still hold the message (a read of the record, not a new run) | ClaudeDevKit, retro
- Re-check: read `timeout` of the Bash tool_use before each "after running for 180s" result in a subagent transcript (`grep -o 'after running for 180s' agent-<id>.jsonl`) | safe
- Status: checked

### A dev-kit coder subagent has no Monitor tool
- What happens: A subagent of type `dev-kit:coder` (tools Read, Grep, Glob, Bash, Edit, Write) that follows the hint after a long run to use Monitor gets "No such tool available: Monitor. Monitor is not among the tools available here. Continue with the tools you have".
- Workaround: the caller runs the long command (`agents/coder.md`).
- App: subagents | Claude Code: 2.1.332
- Seen: 2026-11-29 | error text | ClaudeDevKit, retro per project, subagent a56852a32288f1320 (agentType dev-kit:coder)
- Seen: 2026-12-18 | the recorded transcript still holds the error (a read of the record, not a new run) | ClaudeDevKit, retro
- Seen: 2026-12-19 (2.1.353) | the recorded transcript still holds the error (a read of the record, not a new run) | ClaudeDevKit, retro
- Seen: 2026-12-23 (2.1.357) | the recorded transcript still holds the error (a read of the record, not a new run) | ClaudeDevKit, retro
- Seen: 2026-12-25 (2.1.358) | the recorded transcript still holds the error (a read of the record, not a new run) | ClaudeDevKit, retro
- Re-check: run a `dev-kit:coder` subagent on a long command and have it call Monitor (starts a subagent; the recorded transcript agent-a56852a32288f1320 is no longer on disk, seen 2026-12-30) | owner-only
- Status: checked

### A subagent's prompt cache lives 5 minutes; `cacheTtl: 1h` gives 1 hour
- What happens: A subagent's prompt cache lives 5 minutes by default; `experimental: cacheTtl: 1h` in the agent file gives 1 hour. A subagent's transcript is `~/.claude/projects/<project>/<session>/subagents/agent-<id>.jsonl`.
- Workaround: none.
- App: subagents | Claude Code: unknown
- Seen: 2026-11-11 | checked on this machine and subscription (the owner's note); the measurement itself is in no findings file or commit of this repo | the earliest trace is the Prishch repo, commit 27a0ce6 of 2026-11-11 (`.claude/agents/core-engineer.md` gets `experimental: cacheTtl: 1h`)
- Seen: 2026-11-23 | measured from transcripts on this machine: summed `ephemeral_1h_input_tokens` and `ephemeral_5m_input_tokens` over 20 Prishch `core-engineer` subagent transcripts (models claude-fable-5-1 and claude-fable-5-2). The 13 runs of 2026-10-26 to 2026-11-11, before `cacheTtl: 1h` was added, wrote only 5-minute cache (1h = 0); the 7 runs after it, 2026-11-11 to 2026-11-23, wrote only 1-hour cache (5m = 0) | Prishch | Claude Code: unknown
- Seen: 2026-12-13 | transcripts of the last 3 days: subagents of 23 types wrote only 5-minute cache; no `core-engineer` run in that window, so the 1-hour part was not re-seen | ClaudeDevKit, retro | Claude Code: 2.1.346
- Seen: 2026-12-17 | transcripts of the last 36 hours: subagents of 26 types wrote only 5-minute cache; no `core-engineer` run, so the 1-hour part was not re-seen | ClaudeDevKit, retro | Claude Code: 2.1.351
- Seen: 2026-12-16 | transcripts of the last 3 days: subagents of 26 types wrote only 5-minute cache; no `core-engineer` run, so the 1-hour part was not re-seen | ClaudeDevKit, retro | Claude Code: 2.1.348
- Seen: 2026-12-15 | transcripts of the last 3 days: subagents of 25 types wrote only 5-minute cache; no `core-engineer` run, so the 1-hour part was not re-seen | ClaudeDevKit, retro | Claude Code: 2.1.347
- Seen: 2026-12-10 | transcripts of the last 13 days: subagents of the types without `cacheTtl: 1h` (the 15 most run) wrote only 5-minute cache; the last `core-engineer` runs, none newer than 2026-11-23, wrote only 1-hour cache | ClaudeDevKit, retro | Claude Code: 2.1.341
- Seen: 2026-12-18 | transcripts of the last 36 hours: subagents of 27 types wrote no 1-hour cache; no `core-engineer` run, so the 1-hour part was not re-seen | ClaudeDevKit, retro | Claude Code: 2.1.352
- Seen: 2026-12-19 (2.1.353) | transcripts of the last 36 hours: subagents of 28 types wrote no 1-hour cache; no `core-engineer` run, so the 1-hour part was not re-seen | ClaudeDevKit, retro
- Seen: 2026-12-23 (2.1.357) | transcripts of the last 36 hours: subagents of 11 types wrote no 1-hour cache; no `core-engineer` run, so the 1-hour part was not re-seen | ClaudeDevKit, retro
- Seen: 2026-12-25 (2.1.358) | subagent transcripts of the last 36 hours: 37 types, 1-hour cache writes only from `dev-kit:core-engineer` (324 lines), so the 1-hour part was re-seen | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | subagent transcripts of the last 36 hours: 20 types wrote no 1-hour cache; no `core-engineer` run, so the 1-hour part was not re-seen | ClaudeDevKit, retro
- Re-check: pick the agent's transcripts by agentType: for each `~/.claude/projects/*/*/subagents/agent-<id>.meta.json` with `"agentType":"core-engineer"`, sum `ephemeral_5m_input_tokens` and `ephemeral_1h_input_tokens` in the matching `agent-<id>.jsonl` (`grep -h cache_creation`); runs after the agent file got `cacheTtl: 1h` should show only 1h writes | safe
- Status: checked

### A main session's prompt cache lives about one hour
- What happens: A main session's prompt cache lives about one hour (leads write a 1-hour cache; 5-minute writes also occur). A warm cache read costs about 1/20 of a cold rewrite. The next turn of a long-waiting session re-reads its whole context at full price: 21 of 22 watcher wakes found the cache cold, each rewrote about 110k and read about 230k tokens.
- Workaround: none for the cache itself; how a session is moved before it expires: `docs/features/lead-keeps-running.md`.
- App: Claude Code sessions | Claude Code: unknown
- Seen: 2026-11-20 | measured from transcripts | ClaudeDevKit, `docs/findings/idle-wake-cost.md`; 2026-12-10 | main transcripts of the last 13 days: over 99% of cache write tokens are 1-hour (the cost figures were not re-measured) | ClaudeDevKit, retro; 2026-12-13 (2.1.346) | main transcripts of the last 3 days: all cache write tokens are 1-hour | ClaudeDevKit, retro; 2026-12-15 (2.1.347) | the same, all 1-hour | ClaudeDevKit, retro; 2026-12-16 (2.1.348) | the same, all 1-hour | ClaudeDevKit, retro; 2026-12-17 (2.1.351) | main transcripts of the last 36 hours, all 1-hour | ClaudeDevKit, retro
- Seen: 2026-12-18 (2.1.352) | main transcripts of the last 36 hours, all cache writes 1-hour | ClaudeDevKit, retro
- Seen: 2026-12-19 (2.1.353) | main transcripts of the last 36 hours, all cache writes 1-hour | ClaudeDevKit, retro
- Seen: 2026-12-23 (2.1.357) | main transcripts of the last 36 hours, all cache writes 1-hour | ClaudeDevKit, retro
- Seen: 2026-12-25 (2.1.358) | main transcripts of the last 36 hours, all cache writes 1-hour | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | main transcripts of the last 36 hours: 1-hour writes 82.1M tokens, 5-minute 0.24M | ClaudeDevKit, retro
- Re-check: read `usage` lines of a long-waiting session's transcript | safe
- Status: checked

### A thinking-only turn is retried at once, and the retry misses the cache entry that turn just wrote when the input ended in plain text
- What happens: After a turn that ends with thinking only, the host drops that answer and resends the same last user message with a second text block, in a system-reminder: "[Your previous response had no visible output. Please continue and produce a user-visible response.]" (see "The host forces a visible reply on some wake-ups, and an empty turn is not accepted"). When the turn's input ended in plain text (a wake message from another session, an owner message), the recorded request (`api-request`, `api-request-blob` lines) shows the original text block with one trailing newline added, so its bytes differ from what was cached, and the retry misses the entry the turn just wrote. Model, betas, parameters and earlier messages are the same; cache age is not the reason (retry 1-2 s later). Example (Prishch 9514dbd1): L715 read 28114, wrote 181795; retry L720 read 30948, wrote 179005; L807 28114/193391, retry L812 30948/190601; the call after reads normally (L816: 221549 read, 133 written). Counts over all projects' main transcripts: text block with exactly one added newline: 323 of 323 warm retries and 41 of 41 cold ones missed the turn's own last entry. Last block a tool result (no newline added): 441 hits, 156 misses (those misses not explained). Nudge sent as its own message: 29 of 29 hits. Cost: with a warm cache the retry still reads the earlier conversation from the older entry and rewrites only the last message (about 0.5-3k tokens). With an expired cache (the turn itself writes over 50k) there is no older entry, so nearly the whole conversation is written twice: 48 cold cases in 32 sessions from 2026-11-08 to 2026-12-18, 42 of them rewritten. Not explained: in 3 cold text cases with the added newline the retry nevertheless read almost everything (9514dbd1 L981/L986: read 229989, wrote 405), in 1 it read part; 7 retries in chains of repeated nudges could not be compared. That the newline is the cause is an inference (byte difference, the counts and the exact-prefix rule of prompt caching), not a live test.
- Workaround: none on our side; the host adds the newline. Any visible text or a tool call in the first answer avoids the retry, but a forced tool call in silent turns was rejected (item p-noop-tool-calls).
- App: Claude Code sessions | Claude Code: 2.1.317-2.1.348
- Seen: 2026-12-18 | read from transcripts on this machine | all projects' main transcripts, example Prishch 9514dbd1
- Re-check: in a transcript after a new Claude Code version, compare the text block in the `api-request-blob` after the nudge with the original user line, and the usage of the two answers | safe
- Status: checked

### Context window by model
- What happens: Fable models, Sonnet 5+, Haiku 5.5 and Opus 4.7+ run with a 1M context by default (no `[1m]` suffix). `CLAUDE_CODE_DISABLE_1M_CONTEXT=1` makes them 200K. Older models have 200K unless the id carries `[1m]`.
- Workaround: none.
- App: models | Claude Code: unknown
- Seen: date not stated | seen live (a fresh Sonnet 5.5 Manager at 80k showed 40% against an assumed 200K); Claude Code docs, "model-config" | ClaudeDevKit, `plugins/dev-kit/scripts/sessions.py`
- Seen: 2026-12-23 | official news, not tried: Opus 5.6 and Sonnet 5.6 have a 1M context | https://platform.claude.com/docs/en/about-claude/models/overview.md, `docs/claude-news/models-overview.md`
- Re-check: read the context share of a fresh session (needs a new session) | owner-only
- Status: doubtful

### Claude Opus 5.6 and Sonnet 5.6 are the default Opus and Sonnet from Claude Code 2.1.354
- What happens: From 2.1.354 `opus` and `sonnet` mean `claude-opus-5-6` and `claude-sonnet-5-6` on most plans (1M context; 4 / 20 USD and 2 / 10 USD per MTok). Effort starts at medium on both, and a level or auto-compact window saved for Opus 5.5 or Sonnet 5.5 does not carry over (set again with `/effort` or `/autocompact`). Picks of 5.5 saved to the account move to 5.6; model IDs in settings stay (`/model claude-opus-5-5` goes back). Sonnet 5.6 has thinking always on, its default effort is medium (5.5 had high), and it errors if `CLAUDE_CODE_EXTRA_BODY` sets thinking to `disabled` or `between_tools`. Opus 5.6 needs 30-day data retention. Anthropic announces better time estimates for both (title only). Seen here: a subagent ran as `claude-sonnet-5-6`; `modelSettings` in `~/.claude/settings.json` holds `autoCompactWindow` for the 5.5 and older models, none for the 5.6 ones. What such a model then does: "Without a saved window, Opus 5.6 subagents auto-compact below 400K, not near 1M".
- Workaround: none needed.
- App: models, Claude Code, API | Claude Code: 2.1.354
- Seen: 2026-12-23 | official changelog and news, only the model id and the settings file read here | https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md, `docs/claude-news/claude-code-changelog.md`; https://platform.claude.com/docs/en/release-notes/overview.md, `docs/claude-news/api-release-notes.md`; https://claude.com/changelog/rss.xml, `docs/claude-news/apps-changelog.md`
- Seen: 2026-12-30 (2.1.358) | `modelSettings` now holds `autoCompactWindow` 600000 for `claude-opus-5-6` | ClaudeDevKit, retro
- Re-check: `claude --version`, then `/model` and `/effort` in a new session (starts a session) | owner-only
- Status: checked (2026-12-23)

### Without a saved window, Opus 5.6 subagents auto-compact below 400K, not near 1M
- What happens: With no `modelSettings` window for `claude-opus-5-6` in `~/.claude/settings.json` (only the 5.5 and older models had one, each 1000000), Opus 5.6 `dev-kit:coder` subagents auto-compacted 42 times in 16 of 31 runs on 2026-12-23 (`compactMetadata.preTokens` 336924 to 396644, trigger `auto`); no coder run since 2026-11-07 had compacted before. Six earlier coder runs passed 337K with no compaction; the Opus 5.5 subagents with the saved 1M window reached 438K. The docs say the `auto` window is 400K on current models, compaction at about 367K (Opus 5.6 is not named there); changelog 2.1.334 says the per-model auto setting moved to near 400K. That `modelSettings` applies to subagents is inferred from this data, not documented. What it costs and what was decided: `docs/findings/model-choice-experiments.md`, "Coder: the compaction window stays at the host's 400K".
- Workaround: none tried. A window saved for the model (`/autocompact`) is the expected way to raise it.
- App: subagents, models | Claude Code: 2.1.357
- Seen: 2026-12-23 (2.1.357) | compact_boundary entries of subagent transcripts, read on 2026-12-24 | local `~/.claude/projects/*/*/subagents/`, retro
- Seen: 2026-11-26 (2.1.332) | Opus 5.5 subagents with the 1M window reached 438K, no compaction (transcripts) | retro
- Seen: 2026-12-24 | official docs, read through a page summary | https://code.claude.com/docs/en/model-config.md; changelog 2.1.334, `docs/claude-news/claude-code-changelog.md`
- Seen: 2026-12-25 (2.1.358) | `dev-kit:coder` subagents of the last 36 hours still auto-compacted at 360-377K `preTokens` (their model not re-read) | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | `modelSettings` now saves `autoCompactWindow` 600000 for `claude-opus-5-6`, so the no-window case is not what runs here any more; no auto compaction in subagent transcripts of the last 36 hours (their sizes not read) | ClaudeDevKit, retro
- Re-check: `grep -l '"model":"claude-opus-5-6"' ~/.claude/projects/*/*/subagents/agent-*.jsonl | xargs grep -ho '"trigger":"auto","preTokens":[0-9]*'`, and read `modelSettings` in `~/.claude/settings.json` | safe
- Status: checked (2026-12-25)

### A subagent's frontmatter can set `autoCompactWindow`, which only lowers the window
- What happens: A subagent's frontmatter and `--agents` definitions may hold `autoCompactWindow` (integer, minimum 100000, from 2.1.296), so the subagent auto-compacts earlier than the main conversation's window. From 2.1.312 it also lowers a window set by `CLAUDE_CODE_AUTO_COMPACT_WINDOW`; it never raises it. Whether it works for a plugin's agents is not documented and not tried.
- Workaround: none needed.
- App: subagents | Claude Code: 2.1.312
- Seen: 2026-12-24 | official docs and changelog, not tried | https://code.claude.com/docs/en/sub-agents.md; `docs/claude-news/claude-code-changelog.md` (2.1.296, 2.1.312)
- Seen: 2026-12-25 (2.1.358) | the docs page read again, the field is listed (`100000` or more, only lowers) | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | the docs page read again, the same | ClaudeDevKit, retro
- Re-check: read `autoCompactWindow` on the sub-agents page of the docs | safe
- Status: checked (2026-12-30)

### API calls written for the 5.5 models can break on the 5.6 models
- What happens: On Opus 5.6 and Sonnet 5.6, code that edits a conversation's system prompt, tools or earlier messages can break; thinking summaries arrive after the reasoning ends, not as a stream; a response with structured outputs or strict tool use can stop with the new stop reason `schema_enforcement_failed`. Sonnet 4.5 is retired on the Claude API; Opus 4.5 retires on 2027-01-22; fast mode is gone for Opus 4.8.
- Workaround: none needed until a model id in our code changes; the migration guides list what to change.
- App: API | Claude Code: unknown
- Seen: 2026-12-23 | official news, not tried | https://platform.claude.com/docs/en/release-notes/overview.md, `docs/claude-news/api-release-notes.md`; https://platform.claude.com/docs/en/about-claude/model-deprecations.md, `docs/claude-news/model-deprecations.md`
- Seen: 2026-12-25 | release notes and deprecations pages read again: `schema_enforcement_failed`, Opus 4.5 retirement 2027-01-22 | ClaudeDevKit, retro
- Seen: 2026-12-30 | the same two pages read again, the same two facts | ClaudeDevKit, retro
- Re-check: read the model pages in the API docs | safe
- Status: checked (2026-12-30)

### Claude Code's own USD figure prices tokens at API rates
- What happens: The USD figure of `/cost` and `costUSD` in session records prices tokens at API rates, so it is not what the subscription costs.
- Workaround: count tokens with weights per kind and model into a share of the weekly limit (`docs/findings/token-weights-and-weekly-limit.md`).
- App: Claude Code | Claude Code: unknown
- Seen: 2026-11-21 | owner's statement, not re-seen | ClaudeDevKit, cost feature
- Re-check: none cheap | owner-only
- Status: doubtful

### A resumed session's file copies old lines with their old timestamps
- What happens: The transcript file of a resumed session copies the old lines with their old timestamps, so the same call shows up twice when files are summed.
- Workaround: count a line once (`retro.py` of the retro slot's plugin and the usage scripts de-duplicate).
- App: Claude Code sessions | Claude Code: unknown
- Seen: 2026-11-16 | measured from transcripts | ClaudeDevKit, `docs/findings/token-weights-and-weekly-limit.md`; 2026-12-10 | files c32e4ad1 and daae93a6 share 461 line uuids, all with the same timestamp; the same on 2026-12-15 and 2026-12-16 | ClaudeDevKit, retro
- Seen: 2026-12-19 (2.1.353) | files c32e4ad1 and daae93a6 still share 461 line uuids, all with the same timestamp (a read of the record, not a new run) | ClaudeDevKit, retro
- Seen: 2026-12-23 (2.1.357) | files c32e4ad1 and daae93a6 still share 461 line uuids with the same timestamps (a read of the record, not a new run) | ClaudeDevKit, retro
- Seen: 2026-12-25 (2.1.358) | files c32e4ad1 and daae93a6 still share 461 line uuids (a read of the record, not a new run) | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | the two files still share 461 line uuids (a read of the record, not a new run) | ClaudeDevKit, retro
- Re-check: compare line ids of a resumed session's file with its parent | safe
- Status: checked

### One message id repeats on several transcript lines
- What happens: One message id repeats on several lines of a transcript, so summing every line over-counts tokens.
- Workaround: count a message id once.
- App: Claude Code sessions | Claude Code: unknown
- Seen: 2026-11-16 | measured from transcripts | ClaudeDevKit, `docs/findings/token-weights-and-weekly-limit.md`; 2026-12-10 | 814 of 838 transcripts of the last 13 days repeat a message id; 2026-12-13 (2.1.346) | 134 of 140 main transcripts of the last 3 days repeat one; 2026-12-15 (2.1.347) | 143 of 144; 2026-12-16 (2.1.348) | 101 of 101; 2026-12-17 (2.1.351) | 73 of 73 | ClaudeDevKit, retro
- Seen: 2026-12-18 (2.1.352) | 88 of 88 main transcripts of the last 36 hours repeat a message id | ClaudeDevKit, retro
- Seen: 2026-12-19 (2.1.353) | 128 of 135 main transcripts of the last 36 hours repeat a message id | ClaudeDevKit, retro
- Seen: 2026-12-23 (2.1.357) | 20 of 20 main transcripts of the last 36 hours repeat a message id | ClaudeDevKit, retro
- Seen: 2026-12-23 | official changelog 2.1.354, not tried: fixed `/usage` Stats showing token totals two to three times too high (each response now counts once) | https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md, `docs/claude-news/claude-code-changelog.md`
- Seen: 2026-12-25 (2.1.358) | 253 of 265 main transcripts of the last 36 hours repeat a message id | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | 50 of 52 main transcripts of the last 36 hours repeat a message id | ClaudeDevKit, retro
- Re-check: count equal message ids in one transcript | safe
- Status: checked
### A `SessionStart` hook's `additionalContext` reaches a subagent only after the subagent compacts; a `SubagentStart` hook's reaches it at its start
- What happens: At a subagent's start a `SessionStart` hook's `additionalContext` does not reach it, a `SubagentStart` hook's does. When the subagent auto-compacts, `SessionStart` fires for it with `source: "compact"`; the hook input then holds the subagent's `agent_id` and `agent_type`, while `session_id` and `transcript_path` are the parent session's. A main session's `SessionStart` at startup holds no `agent_id`. `SubagentStart` does not fire again after the compaction (2 compactions: 2 `SessionStart`, 1 `SubagentStart`). So a hook that prints session rules on `SessionStart` without looking at `agent_id` gives a compacted subagent the full session text (seen in 6 `dev-kit:coder` subagents, 12 injections of 38K characters). Per the changelog, 2.1.323 fixed `PreCompact`, `PostCompact` and post-compaction `SessionStart` hooks not receiving `agent_id` and `agent_type` in a subagent.
- Workaround: give a subagent its extra context from a `SubagentStart` hook; in a `SessionStart` hook, treat an input with `agent_id` as a subagent (agent-kit `hooks/session-line.py` does so).
- App: subagents, hooks | Claude Code: 2.1.358
- Seen: 2026-12-11 (2.1.341) | live test: headless `claude -p --plugin-dir` with a throwaway plugin, model haiku (start of a subagent only) | ClaudeDevKit, the plan discuss-rules-plugin (deleted, in commit 444c8940), «Build log» (a)
- Seen: 2026-12-25 (2.1.358) | live test: headless `claude -p --plugin-dir` with a throwaway plugin that dumps the hook input, a haiku subagent with auto-compact window 100000 | ClaudeDevKit, the plan retro-defects (deleted, in commit 498ed1f7)
- Seen: 2026-12-25 | official changelog 2.1.323 | `docs/claude-news/claude-code-changelog.md`
- Re-check: `claude -p --plugin-dir <throwaway plugin>` with `SessionStart` and `SubagentStart` hooks that dump their input and print a marker, a subagent given enough reading to auto-compact with window 100000 (starts a session and a subagent) | owner-only
- Status: checked (2026-12-25)
- History: until 2026-12-25 the entry read that a `SessionStart` hook's `additionalContext` does not reach a subagent at all (only its start had been tested).

### A deny rule with a leading `*` blocks
- What happens: A deny rule with a leading `*` blocks. `Bash(*example.com*)` refused `curl -sI https://example.com`, the same after `echo hi &&`, and with the URL in a variable set in the same command; `PowerShell(*example.com*)` refused `Invoke-WebRequest ... https://example.com`, also after `Write-Output hi;`. A middle `*` (`Bash(curl*example.com*)`) blocks too (Bash only tested). Controls: with the same rule example.org ran; with no rule example.com ran. Error: "Permission to use Bash with command ... has been denied."
- Workaround: none needed.
- App: Bash tool, PowerShell tool, permissions | Claude Code: 2.1.352
- Seen: 2026-12-18 | live headless runs `claude -p --model haiku --setting-sources project --permission-mode bypassPermissions` in a throwaway folder, none of our hooks, one command per run, judged by the tool result | ClaudeDevKit, task host-checks
- Re-check: the same run with a harmless host (starts a session) | owner-only
- Status: checked (2026-12-18)

## Windows shell

### Windows PowerShell 5.1 cuts a prompt at the first double quote
- What happens: Windows PowerShell 5.1 does not escape a double quote inside an argument to a native command, so a prompt passed to `claude` is cut at the first `"` (a Manager got only the first word).
- Workaround: no `"` in the prompt (use «» and single quotes), a single-quoted here-string, or `start-session.ps1`, which escapes.
- App: Windows PowerShell 5.1 | Claude Code: unknown
- Seen: 2026-11-15 | live | Zhratva
- Re-check: `claude -p 'say "hi there" please'` in Windows PowerShell 5.1 | owner-only
- Status: checked

### Git Bash rewrites a prompt that starts with `/` and `C:/` paths
- What happens: Git Bash rewrites a prompt that starts with `/` and any `C:/...` path in it. A `claude -p "/compact"` argument became the Windows path `C:/Program Files/Git/compact`. The same holds after `--`: `claude ... -- /clear` is turned into a Windows path.
- Workaround: run `claude ...` from PowerShell, or set `MSYS_NO_PATHCONV=1` in Git Bash (it kept `/clear` a prompt on 2026-11-23).
- App: Bash tool (Git Bash) | Claude Code: 2.1.357
- Seen: date not stated | check not stated | project-lead skill; 2026-12-11 | live test: `claude -p "/compact"` in Git Bash, mangled without `MSYS_NO_PATHCONV=1` | ClaudeDevKit, the plan discuss-rules-plugin (deleted, in commit 444c8940), «Build log» (a)
- Seen: 2026-12-23 (2.1.357) | live test: `claude ... -- /clear` from Git Bash, `MSYS_NO_PATHCONV=1` prevents it | ClaudeDevKit, automatic-switch
- Re-check: run `claude -p '/help'` in the Bash tool, with and without `MSYS_NO_PATHCONV=1` | owner-only
- Status: checked (2026-12-11)

### Plugin `bin` commands run only in the Bash tool
- What happens: A plugin's `bin` folder is on the PATH of the Bash tool only. In the PowerShell tool an extensionless bin file (e.g. `dev-kit-app stop --project ...`) is not run: Windows opens the «Pick an app» window instead, and with `2>$null` the agent sees no error. In the home folder the bin files are not on the PATH.
- Workaround: run the `bin` commands (`dev-kit-sessions`, `dev-kit-app`) in the Bash tool. The agent-kit hook `windows-traps.py` refuses such a PowerShell call (dev-kit 0.1.138, in agent-kit since 0.1.0).
- App: Bash tool, PowerShell tool, plugins | Claude Code: 2.1.351
- Seen: 2026-12-13, 2026-12-15 (2.1.347), 2026-12-16 (2.1.348) and 2026-12-17 (2.1.351) | `which dev-kit-sessions` in the Bash tool found the plugin's `bin` file (the PowerShell run of a bin file was not re-run) | ClaudeDevKit, retro
- Seen: 2026-11-26 | transcript read (two PowerShell calls of `dev-kit-app stop` at 10:58:20Z and 11:11:24Z) and the owner's screenshot of two «Pick an app» windows the same day | Prishch, lead session 7f750d10; earlier: date not stated | check not stated | project-lead skill
- Seen: 2026-12-18 (2.1.352) | `which dev-kit-sessions` in the Bash tool found the plugin's `bin` file (the PowerShell part not re-run) | ClaudeDevKit, retro
- Seen: 2026-12-19 (2.1.353) | `which` in the Bash tool found the plugin's `bin` file; `Get-Command` in Windows PowerShell returned the same extensionless file (not run) | ClaudeDevKit, retro
- Seen: 2026-12-23 (2.1.357) | `which` in the Bash tool found the plugin's `bin` file; `Get-Command` in Windows PowerShell returned the same extensionless file (not run) | ClaudeDevKit, retro
- Seen: 2026-12-25 (2.1.358) | `which` in the Bash tool found the plugin's `bin` file; `Get-Command` in Windows PowerShell returned the same extensionless file (not run) | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | the same (not run) | ClaudeDevKit, retro
- Re-check: `which dev-kit-sessions` in the Bash tool, and `Get-Command dev-kit-sessions` in the PowerShell tool (a run of a bin file there opens «Pick an app», so do not run it) | safe
- Status: checked
- History: until 2026-11-26 the PowerShell part was not recorded (status doubtful, date not stated). The home-folder PATH part has no sighting yet.

### Git Bash may run with path conversion off in background sessions
- What happens: Git Bash may run with path conversion off in background sessions, so a `/c/...` path reaches Windows python or node unchanged.
- Workaround: `cygpath` gives them a path they can open.
- App: Bash tool, background sessions | Claude Code: unknown
- Seen: date not stated | "as seen in background sessions" | plugin `bin` scripts
- Re-check: `echo $MSYS_NO_PATHCONV` in a throwaway background session | owner-only
- Status: doubtful

### The PowerShell tool keeps its folder between calls
- What happens: The PowerShell tool keeps its folder between calls. A shell left inside a worktree locks the folder, so `git worktree remove` later fails with "Permission denied".
- Workaround: `Pop-Location` or `Set-Location <main>` before removing the worktree.
- App: PowerShell tool | Claude Code: unknown
- Seen: 2026-11-15 | live | Zhratva
- Re-check: in the PowerShell tool `cd` into a throwaway worktree, then in a later call `git worktree remove` it | owner-only
- Status: checked

### Removing a folder with a junction may delete the target's data
- What happens: Removing a folder that holds a junction with `Remove-Item`, `rm -r` or `--force` may delete the data of the main checkout it points to. Not tested.
- Workaround: `cmd /c rmdir "<path>"` with no `/s`.
- App: Windows | Claude Code: unknown
- Seen: date not stated | not tested | project-lead skill
- Re-check: make a junction to a throwaway folder in a throwaway directory and remove it each way (`Remove-Item` is PowerShell) | owner-only
- Status: doubtful

### PowerShell `Remove-Item` with a variable path is not held, but a glob or a root child is refused
- What happens: PowerShell `Remove-Item` with a variable path is not held: `Remove-Item -Recurse $x`, `-Recurse -Force $env:X`, `"$J/$b"` in a foreach, `rm -r $x`, `(Join-Path $x 'd')` all ran (unlike Bash `rm`, see "An rm with a variable path asks for permission even in bypassPermissions"). A glob target (`shots/*`, `"$x/*"`, recursive or not) or a child of the drive root is refused at once, with no prompt: "Remove-Item on system path '...' is blocked. This path is protected from removal." Not checked in a background session.
- Workaround: a literal path, or `Get-ChildItem <dir> -Filter <pattern> | Remove-Item` (this workaround is not tested).
- App: PowerShell tool | Claude Code: 2.1.352
- Seen: 2026-12-18 | live headless runs `claude -p --model haiku --setting-sources project --permission-mode bypassPermissions` in a throwaway folder, none of our hooks, one command per run, judged by the tool result and by which files were gone | ClaudeDevKit, task host-checks
- Seen: 2.1.308 and 2.1.321 (dates not recorded) | the same error text, desktop sessions | not recorded
- Re-check: a headless run as above with `Remove-Item -Recurse $x` and with `Remove-Item shots/*` in a throwaway folder (starts a session) | owner-only
- Status: checked (2026-12-18)

### Python on Windows crashes printing Cyrillic, and `-I` ignores the UTF-8 variables
- What happens: The Python console on Windows is cp1252, so printing Cyrillic crashes with `UnicodeEncodeError`. `-I` ignores `PYTHONIOENCODING` and `PYTHONUTF8`. About 130 encoding failures were in the hook data.
- Workaround: run `python -X utf8 ...`; add `-I` only when the script imports nothing beside it. `-I` also drops the script's own folder from `sys.path`, so a script that imports a module beside it ends in an import error (seen 2026-12-02 and 2026-12-10, `python -I -X utf8 scripts/gmail.py`, Job project). `plugins/agent-kit/docs/windows-tools.md` states the same.
- App: Python under the Bash tool | Claude Code: unknown
- Seen: 2026-11-19 | retro; hook data of 2026-11-20 and 2026-11-21 | ClaudeDevKit; 2026-12-15 | plain run through `powershell.exe` ended in `UnicodeEncodeError`, the `-I -X utf8` run printed the letter | ClaudeDevKit, retro; 2026-12-16 | plain run through `powershell.exe` ended in `UnicodeEncodeError` again | ClaudeDevKit, retro; 2026-12-17 (2.1.351) | the same, and the `-I -X utf8` run printed the letter | ClaudeDevKit, retro
- Seen: 2026-12-18 (2.1.352) | plain run through `powershell.exe` ended in `UnicodeEncodeError`, the `-I -X utf8` run printed the letter | ClaudeDevKit, retro
- Seen: 2026-12-19 (2.1.353) | plain run through `powershell.exe` ended in `UnicodeEncodeError`, the `-I -X utf8` run printed the letter | ClaudeDevKit, retro
- Seen: 2026-12-23 (2.1.357) | plain run through `powershell.exe` ended in `UnicodeEncodeError`, the `-I -X utf8` run printed the letter | ClaudeDevKit, retro
- Seen: 2026-12-25 (2.1.358) | plain run through `powershell.exe` ended in `UnicodeEncodeError`, the `-I -X utf8` run printed the letter | ClaudeDevKit, retro
- Seen: 2026-12-30 (2.1.358) | the same | ClaudeDevKit, retro
- Re-check: plain `python -c "print(chr(1111))"` (Cyrillic ї written in ASCII) should end in `UnicodeEncodeError`, and the same with `python -X utf8` prints it (`-I -X utf8` prints it too, but drops the script's folder from `sys.path`); from dev-kit 0.1.170 the windows-traps hook no longer refuses a python launch in the Bash tool but adds `-X utf8` to it, so an agent cannot check the plain form there; the hook's Python check is Bash-only, so an agent runs the plain form in the PowerShell tool | safe
- Status: checked

### Git Bash's `/tmp` and Python's `/tmp` are different folders
- What happens: Git Bash's `/tmp` and Python's `/tmp` are different folders (Python reads `/tmp` as `C:\tmp`).
- Workaround: keep scratch files in `$CLAUDE_JOB_DIR/tmp`, written as a `C:/` path.
- App: Bash tool, Python | Claude Code: unknown
- Seen: 2026-11-19 | retro | ClaudeDevKit
- Re-check: write `/tmp/x` in Git Bash and read it with Python (the agent-kit windows-traps hook refuses `/tmp`, so the owner runs it) | owner-only
- Status: checked

### The `timeout` utility's expiry may kill every Claude session on Windows
- What happens: On 2026-12-07 a dev-kit:coder subagent of L: ClaudeDevKit ran in Git Bash `timeout 170 python -I -X utf8 tools/lint.py ...; timeout 170 python -I -X utf8 -m unittest discover tools/tests`. The test run hit the 170 s limit at 12:20:20Z (no unittest output). Within 10 s the Claude Code background service (daemon, pid 16984) died with no log line, and every background session on the PC died with it. Evidence: `~/.claude/daemon.log` line 5192 is its last line, and line 5198 reads "bg adopt: adopted=0 respawned=0 dead=7"; `~/.claude/<watcher plugin>/logs/servers.log` has DOWN lines at 13:20:48-49 local; `~/PCLogs/pc-2026-12-07.csv` shows claude RAM 3.3 GB -> 1.7 GB between 13:20:19 and 13:20:29. No Windows event and no kill command in any transcript. Counter-observation: the same helper later started the same `timeout 170 ... unittest discover` again; the Lead killed only the python child before the limit, and the service survived. Likely cause, not proven: GNU `timeout` from Git Bash on expiry signals its process group, which on Windows may reach the Claude service tree.
- Workaround: do not run the `timeout` utility in a Bash or PowerShell command; for a foreground call use the tool's own `timeout` parameter, or run a long command in the background, where that parameter does not limit it (see "The Bash tool's `timeout` parameter does not limit a background command"). agent-kit's windows-traps hook moves a leading `timeout` of a foreground Bash call into the tool's `timeout` parameter when it covers the whole command and is within 10 minutes, and refuses the other uses (`docs/features/stop-the-known-windows-shell-traps.md`).
- App: Bash tool, Claude Code background service | Claude Code: unknown
- Seen: 2026-12-07 | daemon.log, servers.log, PC log as above | ClaudeDevKit, L: ClaudeDevKit coder subagent
- Re-check: not safe on the live PC; only in a throwaway VM or with no other sessions running | owner-only
- Status: doubtful

### A large heredoc in the shell fails with "unexpected EOF while looking for matching quote"
- What happens: A heredoc over about 7000 characters fails in the shell wrapper with "unexpected EOF while looking for matching quote". Hundreds of small heredocs worked.
- Workaround: write the file with the Write tool, then run it.
- App: Bash tool | Claude Code: unknown
- Seen: 2026-11-19 | error text in retro data; again 2026-11-20 and 2026-11-21 | ClaudeDevKit
- Seen: 2026-12-23 | official changelog 2.1.354, not tried: fixed long commands being refused or failing to start on Windows (Bash over about 30,000 characters, PowerShell over about 32,000); whether the 7000-character heredoc failure changed is not known | https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md, `docs/claude-news/claude-code-changelog.md`
- Re-check: a heredoc of 8000 characters in the Bash tool, run by the owner with the agent-kit windows-traps hook off (the hook refuses it or, in a bypassPermissions session with a quoted delimiter, moves its body into a file, so an agent's passing run proves nothing about this failure) | owner-only
- Status: checked

### `| Select-Object -First 1` on a native command leaves a wrong exit code
- What happens: `... | Select-Object -First 1` on a native command cuts the pipe and leaves exit code -1 or 255 although the command succeeded.
- Workaround: capture all output first, then pick the line.
- App: PowerShell | Claude Code: unknown
- Seen: date not stated | check not stated | the watcher's scripts
- Re-check: in PowerShell, `python -c "print(1);print(2)" | Select-Object -First 1; $LASTEXITCODE` | owner-only
- Status: doubtful

### Windows PowerShell decodes a native program's output with the console code page
- What happens: Windows PowerShell decodes the output of a native program with the console code page, so Cyrillic session names became mojibake.
- Workaround: set `[Console]::OutputEncoding` to UTF-8 around the python calls.
- App: Windows PowerShell 5.1 | Claude Code: unknown
- Seen: date not stated | seen | the watcher's scripts
- Re-check: print Cyrillic from python through Windows PowerShell with and without the setting | owner-only
- Status: doubtful

### Windows PowerShell 5.1 misreads Cyrillic in a script saved without a BOM
- What happens: Windows PowerShell 5.1 misreads Cyrillic in a `.ps1` or `.psd1` file saved without a BOM.
- Workaround: save these files as UTF-8 with BOM.
- App: Windows PowerShell 5.1 | Claude Code: unknown
- Seen: date not stated | check not stated | the watcher's scripts
- Re-check: run a `.ps1` with a Cyrillic string, saved without a BOM, in Windows PowerShell 5.1 | owner-only
- Status: doubtful

### Windows scheduled tasks start hidden windows that die when the task ends
- What happens: A Windows scheduled task starts hidden windows that die after the task ends.
- Workaround: a Startup-folder shortcut is used instead.
- App: Windows | Claude Code: unknown
- Seen: date not stated | check not stated | the watcher's scripts
- Re-check: none cheap | owner-only
- Status: doubtful

### Claude Code blocks a lone long `sleep`
- What happens: Claude Code itself already refuses a lone long `sleep` or `Start-Sleep`; the same commands with `run_in_background: true` run.
- Workaround: run long waits in the background.
- App: Bash and PowerShell tools | Claude Code: 2.1.347
- Seen: 2026-12-13 and 2026-12-15 (2.1.347) | `sleep 90` in the Bash tool refused: "Blocked: standalone sleep 90. ..." | ClaudeDevKit, retro
- Seen: 2026-11-23 | live test (both refused, the same commands in the background ran) | ClaudeDevKit, the plan long-commands (deleted, in commit 4856803); 2026-12-10 (2.1.341) | `sleep 90` in the Bash tool refused: "Blocked: standalone sleep 90. To wait for a condition, use Monitor with an until-loop ..." | ClaudeDevKit, retro
- Re-check: `sleep 90` in the Bash tool, then with `run_in_background`; on 2026-12-17 (2.1.351) our own agent-kit PreToolUse hook refused the call first, so the built-in refusal shows only with that hook off | owner-only
- Status: checked
