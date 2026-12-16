# Talk: captions of pictures sent to the owner

Status: talk started 2026-12-16 by the Lead (owner's ask via «Discuss: Картка нового типу страви», Zhratva).

Owner's words: «Запусти дискашн у CloudDevKit. Тобто попроси ліда, щоб запустив дискашн стосовно цього.»; earlier: «Ти порушив правило, яке вказує, що кожне фото повинно мати підпис.»

What happened (from that session, 2026-12-16): it sent the owner 5 mockup screenshots, each by its own SendUserFile with display: render and a caption (number + a line in <u>...</u>), the calls in parallel. In Claude on the phone (Android, Remote Control) the pictures showed with no caption at all. The fact is in plugins/dev-kit/claude-facts.md (marked doubtful: cause unknown - render, parallel calls or <u>). The session proposed: print the caption right on the picture (as web-kit's pair picture prints its title), so it shows in every Claude app; the owner did not answer and asked for this talk.

Goal of the talk: agree how every picture sent to the owner carries a caption he sees in every Claude app.

## Findings of the talk (live test with the owner, Android phone, 2026-12-16)

- A `SendUserFile` caption never shows in Claude on the phone: plain caption, no display, `render`, `attach`,
  `proactive`, two in parallel, `<u>` - none showed. Not a cause we can fix; facts written in
  `plugins/dev-kit/claude-facts.md`.
- On the phone a picture replaces the text the session wrote right before it in the same turn; blank lines do not help.
  Only the turn's final text stays.
- A picture the main session opens with its own `Read` shows on the phone as an extra picture (a duplicate); one a
  subagent opens does not (tested twice).

## Owner's approval

Agreed 2026-12-16, point by point with the owner.

1. Caption printed on the picture, automatically. A PreToolUse hook on `SendUserFile` (agent-kit, so every project
   gets it) takes the call's `caption`, and for each picture file (`.png`, `.jpg`, `.jpeg`) writes a copy with the
   caption drawn in a white strip on top, then swaps the copy into `files` through `updatedInput` (no permission
   decision). The session writes nothing extra: it sends the plain picture with its caption as now. On the PC the
   owner sees the caption twice (as text beside the picture and on it); on the phone only on it. Owner: «Добре,
   давай так спробуємо.»
2. The look, agreed on test pictures (the working prototype is `caption_hook.py` from the talk, copied into the
   task as the starting point - see below):
   - white strip on top, dark text (#141414), left-aligned, Arial; the picture under it unchanged;
   - font size `max(14, w // 40, min(w, int(h * 1.4)) // 28)` px (keeps it small on wide pictures and readable on very
     wide ones, owner checked 1920x1080, 2400x900, 5120x1440, 3840x2160, 2160x3840, 3000x3000 JPG, 300x200, a tall
     phone screenshot);
   - padding a third of the font size, line height 1.2 of it; long captions wrap at the picture's width minus two font
     sizes;
   - the caption's `<u>` and `</u>` marks are dropped; each caption line is its own line on the picture;
   - characters the font cannot draw (emoji) are dropped, since they render as an empty box;
   - any failure (no Pillow, unreadable file) leaves that file as it was: the send never breaks;
   - emoji are found by code point (above U+FFFF, and U+2600-U+27BF, U+FE0F, U+200D) and removed before drawing;
   - font: `arial.ttf`, else Pillow's `ImageFont.load_default(size)`;
   - each call writes its copies into its own new temp folder, so same-named files from one call or from parallel
     sessions never overwrite each other.
   Settled by the talk session (builder details, not asked): one picture per `SendUserFile` call, since one call has
   one caption; agent-kit's pictures rule says so, and the hook stamps the caption only when the call carries one
   picture file (several picture files in one call: left as they are).
2a. A picture send with no caption (empty or missing `caption`, at least one picture file) is refused by the same hook
   (`permissionDecision: deny`) with a reason telling the session to add a caption and send again. Owner: «Так» to
   «Якщо сесія шле картинку без підпису, скрипт не пропускає її і просить додати підпис?».
3. The reply's last text repeats the numbered list of the captions of the pictures sent in that turn (owner's «так»
   to the caption-on-picture question, which named this list).
4. A session that wants to check a picture before sending it (its look, a screenshot) has a subagent open it, never its
   own `Read`, so the owner gets no duplicate on the phone. Owner: «Okay».
5. Rule (agent-kit `rules.md`, "Reply style", sharpen the "No details or technical terms unasked..." lines, no second
   copy): a reply says only what the user must see or do now: no reason why, no history of what was sent or tried, no
   run of item names (a group goes by one phrase). Owner: «Добре» to «Записати: писати лише те, що треба побачити чи
   зробити зараз, без причин, історії й переліку назв?».
6. Reply form when a reply holds both a topic question and a rule-edit proposal (agent-kit "Rule edits" and
   "Questions to the user"): two sections - the topic question(s) under their own bold title, then a line `---` and a
   section «**Нове правило**» with «Чому: ...», «Як буде: ...» and the numbered «Записати: ...? (<де>, <пряма правка
   чи беклог>)» item with its «Рекомендую:» line; numbering runs on across both sections; the reply ends with the bold
   line «**Приймаєш мої поради до обох?**» (as the Lead's window does), so a bare «так» answers both and «1 так, 2 ні»
   answers each. Owner: «жирним текстом приймаєш мої поради, це саме краще». In such a reply the topic section's title
   is «**Тема: <тема кількома словами>**» in place of «**Питання:**»; each item keeps its «Рекомендую:» line; a reply
   with no rule proposal keeps the usual «**Питання:**» block.

Prototype from the talk: `plans/discuss-picture-captions-hook.py` (to be moved into agent-kit's hooks and finished).
