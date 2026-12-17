# Talk: readable labels on screenshots sent to the owner

Status: talk started 2026-12-16 by the Lead (owner's ask via «L: Zhratva»).

Owner's words (in «Discuss: Три картки в Перевірці», Zhratva, 2026-12-16): «Скажи Ліду, щоб запустив Disqus ще один по створенню скріншотів, бо зараз скріншоти нечитабельні, тобто ці надписи над скріншотами.»

What happened: «mockup - built» pairs sent with SendUserFile; the pair's title above the picture and the caption the agent-kit hook plugins/agent-kit/hooks/picture-caption.py prints on it (built today, plans/discuss-picture-captions.md) cannot be read by the owner. Examples: C:/Users/korov/MyRepositories/Zhratva/.claude/worktrees/review-cards-review/.agent-env/review-shots/pair-*.png. The rules live in agent-kit (picture caption hook, «Answering» on pictures) and web-kit (the pair picture).

Goal of the talk: agree how screenshots and their labels look so the owner reads them on his phone and desktop.

## Findings of the talk

- Owner (2026-12-16): zooming a picture a little is fine; the problem is the huge size gap between the caption the hook prints on top and the pair's own title and «Мокап»/«Зроблено» labels. On pair-1 (4611x1640) the hook's caption is 115 px, the pair title and labels 45 px; the title is printed twice (caption strip and pair title).
- Owner: the caption's text size should depend on how much text it has; he wants samples checked by a helper before he sees them.
- Samples (9, generator in the job's tmp folder): caption size from 1x to 2x the label size, by text amount, balanced wrapping; labels bold, centred over each half, at least picture width/60; pair's own title line dropped. Note: today's pair.mjs labels come out left-aligned, not centred (checked on pair-2: label at x 23-126 of a 943-wide half).
- Owner on that round: the caption did not fill the allowed width, stuck to the left, extra lines made the picture taller. Round 3: each caption line sized to fill the width in one row (1x-2.5x label size), rows centred, a line that must wrap is split into balanced rows.
- Owner on round 3: the caption is far too big next to «Мокап»/«Зроблено» (ex1 was 2.5x). Round 4: caption at most 1.25x the label size. Owner also suggested dropping the list of picture captions repeated at the end of a reply, since captions are printed on the pictures now.
- Owner on round 4: relative sizes are better; too much empty vertical space in the caption strip. Round 5: tighter padding. Owner's own rule request (his request = yes): in the two-section reply (topic question + rule proposal), both section titles start with «Питання:» - «**Питання: <тема кількома словами>**» and «**Питання: Нове правило**», so the title shows both the kind and what it is about.
- Owner, 2026-12-17, «Так» to all three: keep round-5's narrow padding (samples 2 and 5); rule: no list of picture captions repeated at the end of a reply; rule: a helper checks a mockup for cut or clipped text before it is shown.
- Prototype: `plans/discuss-readable-shots-proto/` (`gen.py` helpers, `make.py` builds the 9 samples; current choice is `caption3(..., 1.25)` with tighter padding, `relabel` for bold centred labels at least width/60). Samples were sent as .webp so the caption hook does not stamp them a second time.

## Owner's approval

Owner's «Так», 2026-12-17, to the talk's result. To build:

1. agent-kit caption hook (`plugins/agent-kit/hooks/picture-caption.py`): caption text size depends on its amount - each line sized to fill the width in one row, at most 1.25x the pair's «Мокап»/«Зроблено» label size and never smaller; rows centred; a line that must wrap is split into balanced rows; narrow padding as in round 5 (`plans/discuss-readable-shots-proto/make.py`, `caption3(..., 1.25)`).
2. web-kit pair picture (`plugins/web-kit/scripts/pair.mjs`): drop the pair's own title line (the hook caption is the title); «Мокап»/«Зроблено» bold, centred over each half, at least picture width/60 (today they are left-aligned).
3. agent-kit rules, «Answering» on pictures: the reply no longer repeats the numbered list of picture captions.
4. agent-kit rules: a mockup or sample picture is checked by a helper for cut or clipped text before it is shown to the owner.
5. agent-kit rules, «Rule edits»: in the two-section reply both section titles start with «Питання:» - «**Питання: <тема кількома словами>**» and «**Питання: Нове правило**».

Settled by the talk session after the closing check (builder details from the owner's words, not asked):

- This approval supersedes, in `plans/discuss-picture-captions.md` «Owner's approval», item 3 (the repeated caption list is gone) and, for all pictures, item 2's left alignment and padding: captions are centred, padding `max(4, size // 6)` above and below, line height 1.15 of the size, text width up to 96% of the picture (round 5, approved samples 2 and 5; `caption3` in `plans/discuss-readable-shots-proto/gen.py`).
- How the hook knows the label size: `pair.mjs` writes it into the PNG (a text chunk, e.g. `pair-label-px`); the hook reads it and applies item 1 above. A picture without it (not a pair) keeps the old size formula of `discuss-picture-captions.md` item 2, since only pairs carry labels to match.
- Item 4's check covers mockups, sample sets and «Мокап/Зроблено» pairs shown to the owner: a cheap read-only helper looks at each picture for cut, clipped or overlapping text before it is sent.

## Build (2026-12-17)

Built on branch `c/readable-shots-build`: agent-kit 0.2.18 (caption hook sizes to a pair's `pair-label-px`, centred balanced rows for all pictures; rules: no repeated caption list, a helper checks mockups for cut text; topic and rule titles start with «Питання:», in `values.json` and the owner's `agent-kit.json`), web-kit 0.4.23 (`pair.mjs`: no title line, `--title` ignored, bold centred labels at least width/60, label size written as a PNG text chunk). Tested: a sample pair stamped by the hook reads `pair-label-px` and centres the caption. Left as is: word-caps.py still exempts a repeated caption list (harmless now).

Spend: subscription only, API 0 USD.
