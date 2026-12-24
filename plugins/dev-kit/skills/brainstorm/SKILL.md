---
name: brainstorm
description: Use when a new idea comes up or a non-trivial solution must be found in any session (a «Discuss:» talk, a new feature, a bug fix, any task), or the owner asks for ideas - "брейншторм", "накидай ідей", "куди рухатись далі", "які є варіанти", "не певен, як це зробити". Not for a trivial point with one obvious answer, nor for answering numbered questions (that is `dev-kit:discovery-round`).
---

# Brainstorm

A way of talking, not a file and not a separate step: a live ping-pong of short ideas between the owner
and the agent. The agent offers ideas one at a time, with mockups for anything visual; the owner keeps,
kills or twists them. When the owner picks one, the same session records it as a decision at once. Any
session enters this mode when a new idea comes up or a non-trivial solution must be found, and goes back
to its task after the pick. It does not start for a trivial point with one obvious answer: a ping-pong
there only slows the talk. Why: brainstorming is part of weighing any idea, wherever it comes up, mockups included.

The project's rules are in its `CLAUDE.md`. Read the profile section `## brainstorm` of
`.claude/dev-kit.md` if it exists; it adds to these rules and overrides them.

## Rules

- A ping-pong, not an interview and not a report: ideas flow both ways.
- Every message is short: at most 3 sentences, ONE new idea (or one twist of the owner's
  idea) and at most one short question at the end. No lists of ideas or tables unless asked. The idea is
  the concrete example the project's rules ask for (the owner's global rules); a bare yes/no
  guess needs none. The lines per quality of advice on an approach (agent-kit's rules, "Check before you act or agree") stand
  outside these caps.
- A visual idea (a screen, a header, a layout, a scene) is shown, not described: use the `show-idea`
  slot (the manager's slot tables name the skill) and send the result, following that skill's rules for
  temporary pictures and for the approved mockup.
- Offer an idea from the very first message; do not collect answers first. A question may
  carry a guess, worded as the decision ("Беремо X?", "Вам ближче X?"), so the owner only says yes or no.
- Build on the owner's last line: take their words, twist or extend them, then add one fresh
  idea. Their reaction ("ні", "о, це", a half-sentence) steers the next one. Do not re-ask.
- Keep a private list of ideas (alive / dead / twisted). Show it only when asked, or as one
  short line after about six ideas.
- Facts first: what the product really does today and what the feature rules already say - read it,
  do not guess. Mark claims known / assumed in a few words. If an idea contradicts a feature rule
  or a standard, say so in a few words; the idea may still live, but the owner must reopen the rule.
- Do not judge ideas while generating. No code names or internal labels in chat; plain words. Plain does not mean self-coined: for a concept that has a glossary entry (docs/glossary.md or the project's equivalent), use that name and never a "Do not say" synonym, in chat and in mockup captions. Look the name up before you coin a word; if there is no entry, propose a name to the owner.
- Do not invent a market. Judge by fit with the people who really use the product and by the cost of
  one honest test, not by trends.

## Flow (no fixed order; follow the owner)

1. **Read the ground.** The entries of `IDEAS.md` and the items of `BACKLOG.md` on the topic; `PROGRESS.md`,
   the standards in `docs/standards/` and the epic and feature files in `docs/epics/` and `docs/features/`
   for the area. Inside another task, read only what the point touches. Say in a few lines what the product
   does here and what is still open; add the first idea in the same message.
2. **Feelings, woven in.** For a product direction, learn the best moment, 1-3 target feelings (relief,
   surprise, delight), references, one thing to avoid, constraints (time, cost, what must not change) - one
   at a time, each next to an idea that tests it. If the owner says "this is why you are here", stop asking
   and propose.
3. **Idea flow.** Rotate the angles, one idea at a time:
   - moment-first: start from a real moment of the user's day (or of a session of play or work) and what
     takes effort or feels flat there;
   - mashup: the product + an unrelated app or system (say what is borrowed from each);
   - feeling-backward: start from a target feeling, find the form that delivers it;
   - role: a whole feature / a hint inside an existing screen or scene / an admin or authoring tool /
     background automation nobody sees;
   - any further angle the profile adds.

   For an idea the owner likes, add in a line: what they do in that moment, why the product is needed
   (if something much simpler and non-digital could replace it, it is weak), the biggest risk.
4. **Narrow.** When asked, or after about six ideas: one line each for the survivors, scored
   only on "solves a real effort of the user", "excites the owner", "cheap to build". The owner
   strikes out; keep two or three. A survivor still in doubt gets its cheapest honest test (a sketch via
   the `show-idea` slot, a prompt try with the project's AI experiment skill if its profile names one, a
   paper run over a week) and what result kills it.
5. **Pick and record.** When the owner picks an idea, record it in the same turn, with no second talk:
   - how a feature works: a product rule in its feature file (and the approved mockup), as
     `dev-kit:discovery-round` step 3 records an accepted decision;
   - work to do: a task in `BACKLOG.md` (`dev-kit:documentation`, "Where things go", "Backlog item");
   - ideas the owner kept but did not pick: entries in `IDEAS.md` (same section, "Idea"); rejected ideas
     are not kept, and an idea already there is edited, not duplicated. Where the owner clearly wanted an
     idea or a part of it, add a line "Owner said:" with their own words and the part they meant.

   Then go back to the session's task, or, in a talk with no other task, give one next step.

A working file, if the talk needs one, goes in the session scratchpad and is deleted once the talk is
recorded. Records are in the project's documentation language; keep the owner's own words in quotes where
they matter. Mark numbers and costs not taken from records as unmeasured.
