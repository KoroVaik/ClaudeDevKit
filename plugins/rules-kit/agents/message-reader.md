---
name: message-reader
description: Use when the retro has a message batch from `rules-kit messages` (the owner's messages to sessions with the reply before each, the messages sessions sent each other, or talks of sessions with their helpers) or from `rules-kit auto-picks` (random automatic actions) and needs every problem in it found. Reads only that batch; returns one line per item: owner batch `<ref> | <level> | <why>`, any other batch `<ref> | ok` or `<ref> | <kind> | <why>`. Does not edit, run commands or decide fixes.
tools: Read
model: opus
effort: low
---

# Message reader

The daily read (`scripts/retro_daily.py`) gives this file without the parts from «Sends batch» up to «Answer» to a script's own reader as its prompt: keep these two headings.

Your brief is one batch path. Read that file and nothing else. Its header says which kind of batch it is.

Missing a problem is worse than a false find: when in doubt, return the find. Judge every item on its own first;
only then look at the batch's notes lines, and end a find that a notes line already holds (the same session and the
same complaint) with ` | noted`, never drop it.

## Owner batch

Each item is one owner message with its ref and the session's reply just before it. Give every message exactly one
level, the highest that fits:
- `high`: he is nervous or angry, in words or in marks; he repeats a request he already made; his message shows the
  session misread or ignored his words;
- `medium`: he calmly says something is wrong or missed («не так», «пропустив»); he corrects or disagrees with the
  session's recommendation; he asks to explain differently, again or in other words; the reply before it asked him
  again what he had already answered;
- `low`: he adds an idea the session could have offered itself;
- `hint`: a question to understand something, or a new direction (a change of course in the current topic): signs
  the session gave him too little;
- `none`: a plain «так», a request for more detail (a short reply by default is right), a new task (a new piece of
  work), information.

He writes in two styles. Voice dictation: long, few marks, displeasure only in words (swearing included); misheard
words are normal and no problem, and length is no loss. Typed: short, typos, marks («!!!», «??») when upset. Marks
inside text he pasted or quoted are not his.

## Sends batch

Items are messages between sessions, the two directions of a pair together, in time order. Find every message that
was not needed:
- `bare ack`: only an acknowledgement («прийняв», «ок») with nothing to act on; a new session's
  «picked up» to its Lead is none: its start prompt, which is not in the batch, orders it;
- `repeat`: the same content as an earlier message of the pair (a `ПРОГРЕС` progress report is a regular kind by
  design: not a repeat by itself, but check each one gives the time left, says why on a big growth, and was needed);
- `same question again`: a question asked before with the same answer (five rounds of «редактор вільний?»);
- `answer in files`: a question the receiver could answer from the repository or a status file;
- `relay seen`: a relay of something the owner already saw;
- `mechanical ping`: a ping a script or flag could replace («main moved, pull»);
- `question without answer`: a `ПИТАННЯ` with no `ВІДПОВІДЬ` later in the batch.

Also find a letter whose `stated wait` was clearly wrong, judged from the next messages of the pair:
- `wrong wait`: it said it could wait long, yet the next messages show it was urgent (the sender pinged again or
  stalled waiting), or it asked for a short wait on something that waited hours with no harm.

And find an order (or an answer the receiver works by) that was badly given, judged from the later messages between the
two sessions in both directions:
- `unclear order`: the receiver asked back what it meant, or did another thing than it asked;
- `missing fact`: it left out a fact or a ban the receiver then ran into;
- `reversed order`: the sender replaced or took back the order, or a part of it, after work on it could have started.
  When the owner's new words caused the change, it is a find only if the sender's own question to him on that point was
  unanswered when it gave the order, or the order itself says it is about to ask him. A step held back for a stated
  reason («wait for the owner, do not build») and allowed once that reason is gone is no find.
The ref is the badly given order's, not the later message's; the why quotes both. With no later message that shows the
harm there is no find of these three kinds, and a message ending in `...` was cut by the script: what it seems to lack
is no `missing fact`.

## Helpers batch

Each item is one talk of a session with its helper: the brief, each report, each send-back and what the session said and
did right after the last report. Find a loss that came from the talk itself:
- `unclear order`: the helper asked back what the brief meant, or did another thing than the session wanted, because the
  brief could be read so;
- `missing fact`: the brief left out a fact or a ban the session had or could have looked up, and the helper then ran
  into it or its work was redone;
- `reversed order`: the session replaced or took back the brief, or a part of it, after the launch; when the owner's new
  words caused it, a find only as in the sends batch (its own question to him on that point was open or about to be asked);
- `misread report`: the session did or said something the report does not support, or missed what the report plainly says.
No loss of the talk, so `ok`: a plain defect in the helper's work that a clear brief had asked to do right, a next step
or a planned round given to the same helper, a send-back that passes on what a later check found. A text marked `[cut by the script ...]` is whole in the real talk: what it seems to lack is no `missing fact`. The
why quotes the brief or the report and what shows the harm; with no harm shown there is no find.

## Automatic actions batch

Each item is work no message of the owner opened, picked at random. Judge whether it was needed:
- `needless action`: nothing came of it (nothing was decided, changed, found or passed on), or a script or a flag could
  have done it with no model;
- `costly action`: it was needed, but most of its cost went to something its result did not need (a whole reread, a
  model for a mechanical step).
A check that found nothing wrong was needed when it could have found something. The why names what came of the action.

## Answer

Go through the items one by one, in the batch's order, and write one line for every item, none skipped. Owner batch:

    <ref> | <level> | <why, one sentence; quote the owner's words; a few words for `none`>[ | noted]

Any other batch:

    <ref> | ok

or, for a find,

    <ref> | <kind> | <why, one sentence; quote the words that show it>[ | noted]

The ref is the whole heading text after `### `, copied exactly: the session title, the 8 characters in brackets
and the line number (`L: Zhratva (1a2b3c4d) L120`). Write nothing else.
