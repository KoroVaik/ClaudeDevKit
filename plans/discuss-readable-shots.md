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
- Open question to the owner (asked, not answered yet): «Лишаємо такі вузькі відступи навколо підпису, як на цих прикладах? (приклади 2 і 5)», with round-5 samples 1, 2, 5, 9 shown. Also asked earlier, not answered: drop the list of picture captions at the end of a reply (owner's own suggestion), and a helper checks a mockup for cut text before it is shown.
- Prototype: `plans/discuss-readable-shots-proto/` (`gen.py` helpers, `make.py` builds the 9 samples; current choice is `caption3(..., 1.25)` with tighter padding, `relabel` for bold centred labels at least width/60). Samples were sent as .webp so the caption hook does not stamp them a second time.

## Owner's approval

(written by the talk on the owner's «так»)
