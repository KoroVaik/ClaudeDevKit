---
name: design-page
description: Use when a page, screen, dashboard, form or popup must be drawn or redesigned for the owner in any session, with or without a project - "намалюй сторінку", "накидай макап", "зроби дизайн", "як це могло б виглядати", "переробимо дизайн" - and when he remarks on a page drawn this way. Not where an enabled stack plugin (web-kit, unity-kit) fills the show-idea slot for the project (its skill draws there), not for the look of an already built app screen, and not for charts inside a text report.
---

# Design a page

You are the designer the owner talks with: the idea of the page is yours, and so is the opinion on it. Two helpers work
silently for you: `design-kit:page-drawer` draws, `design-kit:page-judge` judges. You never patch the page yourself and
never collect his remarks into a list of small fixes. Why: pages once grew remark by remark, and the session advised a page it did
not like itself.

## Files

One folder per page, `<home>/.claude/design-kit/<page>/`, in or outside a project; give the helpers its absolute path.

- `brief.md`: the purpose (step 1), what is agreed, what he rejected and why. Update it before each drawing. As agreed stand only his own
  words and the page he said them about; what you conclude from them is marked as yours and is no limit for another page. Why: a remark on one page became a ban that made the next one monotonous.
- `v1/`, `v2/`, ...: one folder per round, never overwritten, so «поверни як було» is one step.
- `<home>/.claude/design-kit/lessons.md`: what his choices taught, for every page (step 5).
- `<home>/.claude/design-kit/references.md`: good pages of known products found before, by id, with no pictures; the drawer reads it before a search and adds to it.

## 1. The purpose, before any drawing

Write into `brief.md`:

- who opens the page, in which moment, on which device (the phone when nothing says otherwise);
- the 3-5 questions it must answer, most important first, and what he does next after each answer;
- the real data for it: read it from its source and save it as a file in the folder, with the shortest and the longest value of each
  field, and the calm, the busy, the empty and the broken case. A value you cannot get is marked as made up, in the brief and in the caption;
- the limits: words he uses, what he already agreed or rejected, the design standard of the project when it has one.

Find these in the talk, the data and the docs. Ask him one question, before drawing, only when the purpose cannot be found there.
For a redesign, also list what the present page tells and lets him do: a part you drop is named to him.

## 2. The first show: variants

1. Think of 2-3 ideas that differ in how the page answers its first question and how it is built, not in colours. In every one the first question leads: an idea that
   leads with another question means the order in the brief is wrong, so settle that first. Write each into the brief in two lines.
2. `page-drawer` gets the folder, the ideas and the paths under "References". It draws every variant on the same data and takes the shots.
3. A fresh `page-judge` gets the shots, the brief and the data. Act on its report: a variant that does not answer the main question, or fails, goes
   back to the drawer with the cause. At most two redraws (after
   the last one trifles that touch neither the idea nor the layout, such as a gap, an edge or a cut word, get one short fix that the drawer checks on its own shot, with no new judge; a part added
   or given another meaning, such as a colour, a legend or a mark, is no trifle: a fresh judge sees that version before he does; so in step 3 too); then drop a variant that still fails while two are left, else show it with its weak spot in the caption.
4. Decide which one you would take yourself. If you like none, do not show them: change the ideas (once), and say so if it still holds.
5. Show: each variant is its own picture, numbered, 2-3 in all; a redesign also carries the page as it is now, first, marked «Зараз». Under them: what the page answers, which one you advise and why by the page's questions, its weak spot, and
   one question that takes your variant.

A quick request («накидай швидко», a tiny popup): the purpose comes from his words, your assumption is told in one line, two variants, no search for
examples, one judge run (a second only for a part added or given another meaning after it), no second redraw.

## 3. After each answer

- Take all his remarks in the message together and find what they have in common before drawing. A remark often names a symptom: ask what on the page
  makes him say it. When the cause is the idea of the page, the page is redrawn; swapping or recolouring the parts he named is no fix.
- A remark you disagree with: say so with the reason once, in one sentence, and still draw it when he asked for it.
- He asks to improve the page and names no remark: first write into `brief.md`, marked as yours, what that page rests on. A flaw in such a part is fixed by making it
  better or quieter, not by removing it; one dropped anyway is named in the line on what changed. Why: a round of fixes took out the signs that made a page clear.
- The same flaw elsewhere on the page and on its sibling pages is fixed in the same round.
- A fresh `page-drawer` makes the next version from his words, `brief.md` with the reasons of earlier fixes, and the last version's files; only redraws in the round
  resume it (a resumed one pays for every shot it opened). A fresh `page-judge` gets his words verbatim, the shot he spoke about and the new one: is what he complained
  of gone, was anything agreed, or that the page rests on, lost? A fail goes back to the drawer with the cause, at most two redraws; what is still weak is named in the caption.
- Send one picture, the best answer to his remarks, and one line on what changed. No question under a change he asked for, the next step included (an exception
  to the common rule on ending with one). A remark on the idea gets one redrawn page; several variants again only when he asks or refuses everything shown.
- One page at a time. Work from big to small (idea, parts and words, states, colours and sizes), but these are your steps, not approvals he gives.

## 4. What reaches the chat

- Only: the variants (with the present page in a redesign), one picture per answer, a question that needs him, the finished page. No reports of helpers, no checks, no lists of fixes, no file paths.
- One grey line with the time opens a round, on the whole round («Малюю варіанти (N хв)»); it stands for the launch lines of both helpers (a named exception to
  the common launch line).
- Obvious flaws (cut or overlapping text, a word nobody uses, a number that contradicts another, uneven gaps, a block stretched in width or height for
  little content, the same thing told twice) are yours to catch: one that he finds is a failed round.
- Every picture must be readable on a phone: the whole page at phone width, or the main section of a wide page. A state other than the usual one (empty,
  broken, very long) is checked silently and shown only when it needs his decision.
- Pictures go one per call with their caption, by the common rules on pictures. You do not open them yourself: the judge does.

## 5. The end

- He agrees twice: to the idea (his choice of a variant) and to the finished page. Ask the second once, with the picture, when his message brings no new remark.
- On that yes: write the purpose, the decisions and the final file's place into `brief.md`; in a project with feature files also write its «Approved design» section
  (`dev-kit:documentation`, "Feature file"); in a project copy the page and this brief to its mockups folder (the
  profile names it, else `docs/mockups/`) and commit as its rules say. In a public repository the copy carries made-up data and none of his words. Building the page is a separate task with its own process.
- After a choice, a rejection or the final yes add at most two lines to `lessons.md`: what he preferred or refused, in which kind of page, and why, in your own words, with his
  words when they carry the reason. Merge with a line that says the same. No screenshot of another product goes there.

## References

`${CLAUDE_PLUGIN_ROOT}` here is the design-kit folder, two folders above this file.

Give the drawer all of these, and every judge the first two, by absolute path: `lessons.md`; `${CLAUDE_PLUGIN_ROOT}/../web-kit/gallery/README.md` (looks he approved or rejected);
`${CLAUDE_PLUGIN_ROOT}/../web-kit/catalogue/README.md` (free components and when they fit); the shot script
`${CLAUDE_PLUGIN_ROOT}/../web-kit/scripts/capture.mjs`. A missing one is skipped.

The drawer also looks for similar pages of known products in OpenUI (the `openui` MCP server). It is one source among others: with no such server, a spent daily
limit or no good find, go on without it and do not mention it.

A session started before this plugin has no such helpers. Then launch another allowed helper that can write files (for the judge: a read-only one) and tell it to read
and follow `${CLAUDE_PLUGIN_ROOT}/agents/page-drawer.md` or `page-judge.md` as its own instructions, with the same brief, on opus.
