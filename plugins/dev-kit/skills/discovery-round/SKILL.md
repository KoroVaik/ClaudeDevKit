---
name: discovery-round
description: Use when the owner answers numbered questions, says "continue" ("продовж"), or discusses how the product should work rather than asking for code.
---

# Discovery round

One round of product discovery: reflect the owner's answers, record accepted product decisions in the
feature, epic, standard or `docs/product.md` they belong to and open questions in `PROGRESS.md`, then ask
the next question with its recommendation, one per message (the first reply of a «Discuss:» session, or a talk on an idea he is still
weighing, opens with a guess of what he wants for him to confirm, step 4). The owner shapes the idea deliberately before any
plan. Your job is to keep the thread, record every answer, and move one step forward per round. The
project's `CLAUDE.md` sets the language rules. Read the profile section `## discovery-round` of
`.claude/dev-kit.md` if it exists; it adds to these steps and overrides them.

## 1. Load context

Read `PROGRESS.md` for current state, open questions, and next steps; read the epic and feature files
in `docs/epics/` and `docs/features/` and the `docs/standards/` files that the answers touch, for the
accepted rules. Open `docs/product.md` or a plan in `plans/` only for the area the answers touch. Read the
`IDEAS.md` entries of that area; a part with an "Owner said:" line is already answered, so do not ask it
again. Record it as accepted when the words are an explicit yes, and ask only what is left open.

When the talk is about how an existing mechanism behaves (a script, a hook, a watcher, who starts or
restarts what), check how it works now in its code and rules before a recommendation, a weak spot or a
plan line rests on it; a sweep over about 100 lines goes to a `dev-kit:investigator`, launched in the
background in the same turn as the first reply (the step 4 guess), never after the owner's «так» to it. Why: a
discussion once planned on a wrong guess about how leads restart, and another started its check only after the
owner's yes.

The same holds for a new mechanism you recommend: a key fact that code and docs cannot settle (does a
failed send succeed after a resume) is checked live during the talk, before the question to the owner,
when the check is cheap and safe: a throwaway background session you start and stop yourself, no real
session touched, no money spent; its lines leave the phone list as `dev-kit:manager`, "A task from the project lead",
sets for a throwaway session. This is a named exception to the owner's global "offer a check that is
not read-only". A check that needs the owner (his device, his sign-in) or is not cheap and safe is asked as a
question during the talk. The agreed plan and the written section hold only build work, never a point
like "check whether X works"; every key fact is checked or answered before the closing topic question is asked. Why: a
discussion yields a build plan, not a plan to test the idea.

## 2. Map the answers

The owner answers by number, sometimes with **their own numbering** that differs from the
questions asked (e.g. answers "42-44" to questions "38-40"). Match by meaning, not by digit.
If an answer is genuinely ambiguous, ask, do not guess. When the owner asks for a push (a sample, a check), or a live
check must show whether something else (a changed session title) notifies his phone, do not do it at once: run
`dev-kit:project-lead`, "Push test with the owner", from step 1. In a live test with the owner (the phone, the
screen), no conclusion is drawn until every step has a clear answer. A «+» or «-» is clear only after a
step that ended with «+ або -» («мінус значить ні», owner) or after a request to act («-»: it did not work), and a «+» after the readiness step of a
push test means "ready" (`dev-kit:project-lead`, "Push test with the owner"; a «-» there gets the step again); a bare sign after any other question, or an
unclear answer, gets the same step again in one line, asking exactly what was or was not seen. Why: a session
once read an unclear «-» as a test result and drew conclusions from it.

- "так" / "ок" / "чудово" → accept the recommendation as asked. A bare short answer («так», «ні», «+», «ок»)
  answers only the question(s) written out in full in your last message that asked one, whatever information
  messages (a helper's result, another session's report, a status) came after it: one written question, that
  question; a question only named there (for example «4 і 5 ще чекають») stays open. A message that clearly is
  not an answer (a new request, a comment, a question back) is read by its meaning. This is one reading, so
  never ask a reading check «Ти мав на увазі X?» about it. Why: sessions asked which question a bare yes
  answered when a status line came after the question, or when other questions were only named
  (owner's talk, 2026-12-08).
- "треба думать" / "окремий флоу" → record as open, offer options next round, don't push.
- "потім" / "поки не біля пк" → the question is postponed: no longer counted or asked (agent-kit's "The count line").
- A counter-proposal → check its key fact in the code or docs first. If it holds, it wins: adjust the
  recommendation, name the checked fact in the reply and record it as the decision; if not, keep the
  recommendation and name the fact. Why: a
  session agreed with the owner with no fact checked.
- A question back ("чим X краще за Y?") → answer it briefly with the trade-off and a
  recommendation; keep the item open until confirmed.

## 3. Record (before replying)

Record each explicitly accepted product decision as "Accepted product rule" in the
`dev-kit:documentation` skill says (feature, epic, standard or `docs/product.md`; the standard also
gives the rule format and how a changed rule is edited). Before recording an open question in
`PROGRESS.md`, read its feature and the plan it links, as "Open question" there says; close one only
when the owner's answer resolves it, and do not mark implementation checks complete. Ideas the owner has
not agreed go to `IDEAS.md`; agreed work not started goes to `BACKLOG.md`. Use the existing headings, in the
project's documentation language. When a point needs new ideas or a non-trivial solution, the talk switches to
`dev-kit:brainstorm` until the owner picks one.

## 4. Reply

The first reply of every «Discuss:» session, and the first message of any talk about an idea the owner is still
weighing (his own words doubt whether to do it, e.g. «думаю над тим, щоб...», «не знаю, чи...»; no question of yours
open), is a guess to confirm, not a round. In at most 4 plain sentences it says how things are now and states in one
concrete sentence what he wants, read from his words, the task file and the backlog entry, then asks him to confirm
it with one yes/no question («Правильно розумію, що ...?») after those sentences; it checks a guess, so it has no
advice line and its count line asks «так чи ні?» (a named exception to the owner's global question format). The guess is never vague, since a wrong one may get a
quick «так». It never asks him to restate what his words already say (goal, reason, example). Only when those
sources do not say what he wants does it ask one open question on what is still unknown instead; that question
asks his view, not a decision, so it has no advice line either and its count line says «відповідай словами».
When the guess is about how a screen looks or should change, it comes with a picture: a screenshot of the screen
as it is now and, when the guess proposes a change of the look, that proposal drawn with the `show-idea` slot. With no
clear proposal yet, the guess is only about what bothers him there.
The first reply never holds a numbered question. Questions with recommendations start once the direction is
confirmed, or when he asks for them; until then each reply is one plain sentence on what he said plus one more
guess or open question of the same kind. Why: talks that opened with a flood of numbered questions, or
made the owner restate his task, stalled; he wants the session to read what he wants and let him confirm it.

Every other reply: one line on what was recorded, then **one question**, numbered 1 as the block below sets:
the most critical point still open. Before asking, settle yourself what the owner's words, the task file and
the backlog entry already answer, and what has only one sensible answer: record that answer without asking (a step that needs his consent by a rule is still asked). Ask only what
is left open, since one answer often settles the next point. In a
«Discuss:» session a change to the rules or to the owner's own work is asked, not settled so: `dev-kit:project-lead`,
[discuss.md](../project-lead/discuss.md), "The talk". The
question stands in the questions block of agent-kit's rules ("Questions to the user"). Why: rounds of several
questions confused the owner, and one answer often settles the next point. Each question is at most 30 words: the question, its example (one real example
from the project, within the question form of the user's rules) and
the **recommendation** with its reason. This skill's questions are its own exception to the owner's global reply cap. A
question about how a screen looks or changes has its pictures (agent-kit's rules, "Answering") in place of the word example. A question about how a
message or text format looks (a chat line, a report, a status line) shows full example lines of the proposed form
above it as its picture, as many as the session finds best; the bracket keeps only the short form. Advice on an approach has its lines per quality above the question, outside its
word cap (agent-kit's rules, "Check before you act or agree"). For a screen: draw it first with the
`show-idea` slot (the manager's slot tables name the skill) and send it with the question every time the question is
shown, even if it was sent before; that skill's show rules decide the form of such a question. With no skill filling
`show-idea`, draw a short ASCII sketch in the message (as `dev-kit:new-feature`, step 2). No long
explanations unless asked.

A question is asked on one concrete example, never as a general case over several: when the answer holds for more cases,
the question asks about one of them and its bracket says the same goes for the rest. A rule-edit question keeps its own
form, with its example line. Why: the owner could not picture a question about several cases at once.

When the owner says in a «Discuss:» session that he does not understand a term, a question or an answer («не розумію»,
«що це означає?»), the next reply is one worked example: one real case from the project, told step by step in his words,
with what the unclear thing does in it; no definition, no second example, no question, against "every other reply" above (an open one stays open and is not
repeated). This wins over the question-back line of step 2; the reading check for unclear cases is agent-kit's («Answering»). Why: a term explained
with more terms stays unclear.

Every idea of the owner and every point from the Lead's topic (a wording, a label, a layout point, a ready
solution) gets the session's own view in the same reply, as an ordinary user of the screen would judge it (where the
eyes go, where the hand clicks): one line on why it may be weak, if it is, and the session's better option worded or
drawn beside the given one, with the recommendation resting on that user view. Silence or a bare swap is a miss. This
applies agent-kit's "Check before you act or agree" to look and wording talks; in the first reply it stays one
sentence beside the guess, with no advice line, save an opinion question of his, which gets its whole verdict.
An idea about how a mechanism works (a script, a flow, a restart) gets the same: the session first reads how it
works now in the code and scripts, then replies with the weak spots found there and its own better design; never
the idea repeated as a list with a question to record it.
An idea in a talk with a stated goal (cheaper, faster, simpler) is also weighed against that goal, in one line:
whether it helps, by the project's records or one counted example, else "not measured", and what gets worse or comes
later because of it.

Each question stands alone: it names the screen or thing it is about in its own words, so the owner need
not recall an earlier screen or message, and no paragraph of facts or numbers comes before the questions.
Why: questions that came after a long block of facts and pointed at a screen shown earlier were hard to answer.

## Boundaries

No code and no scaffolding in this skill. When discovery for an area is done, offer to move
to a plan in `plans/` and let the owner choose. In a session named «Discuss: ...» the end follows
`dev-kit:project-lead`, [discuss.md](../project-lead/discuss.md), "The end of the talk".
