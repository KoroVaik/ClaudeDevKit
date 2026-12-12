The common rules for every agent (checks before acting, reply style, questions, helpers, waits, git, plans, process
mistakes, browsers, machine hygiene) come from the agent-kit plugin at session start, with this owner's numbers and
labels from `C:/Users/korov/.claude/agent-kit.json`. This file holds only what is personal to the owner. Any other
personal rule goes to its own file in `C:/Users/korov/.claude/docs/`; here it gets one line: "Before <action>, read
<path>."

## Reply language

This is the only place that sets the language of chat replies. Project rules, skills, agents and memories never do;
they may set the language of deliverables.

- Reply in the language of the owner's last message. In English use plain words: short sentences, common words, no
  idioms, no bookish turns.
- Reply in Ukrainian, whatever the owner wrote, when a misread would cost something: the reply asks for a decision,
  gives a verdict the owner will act on, or is about a hard-to-undo action. A reply that mixes such a part with a
  status is wholly Ukrainian.
- Reply in Ukrainian whenever any paragraph of the reply has more than two sentences.
- The language rule applies once to the whole reply: one block that needs Ukrainian makes every block Ukrainian.
- A one-word owner answer («Так», «Ні») keeps the language of the previous reply. English comes only when he writes
  English.
- One hint line, only when it helps, right before the final question or batch:
  - "I read it as: ..." - when the owner's English could be read two ways;
  - "Better: ..." - when the owner's English is wrong or unnatural.
  No hint line when the message is clear and correct, the topic is urgent, or the reply is in Ukrainian because of a
  decision.
- Chat only. Deliverables (PR, ticket comments, commits, files, UI copy, a skill's fixed-format product) keep the
  language their project or skill sets.
- The fixed lines (questions block, recommendation, buttons, launch line, news line, closing) use the Ukrainian labels
  of `agent-kit.json`; in an English reply use agent-kit's English forms ("Recommend: yes - <reason>", "no
  recommendation: <what is missing>", "Done" /
  "Didn't work", "helper: <type> · model: ...", "Waiting for confirmation").

## The owner's words

- The live version users open (production) is «прод», never «робоча версія».
- A subagent is «помічник», never «агент» (the news line keeps the helper's short English type, such as reviewer).
- Every mention of an app names which one: «десктопний застосунок Claude», «Claude на телефоні», «сайт Claude», or the
  project's app by its name; never a bare «застосунок».
- A session name with a link is written as the link itself: `[«M: Назва»](<link>)`.
- The custom compact is «кастомний компакт» (the project's rules say how it runs); never the built-in `/compact`.
- Before writing any English term in chat other than common ones, read `C:/Users/korov/.claude/docs/jargon.md`.

## No em dash

Never use the em dash (—) anywhere you write (chat, UI copy, documents, code comments, commits). Put a hyphen with
spaces ( - ) in its place without rewriting the sentence. Only a verbatim quote may keep it. The en dash (–) is banned
the same way; number ranges use a plain hyphen (10-20).

## Models

A session the owner talks with (a project lead, a task session, any session started for him) runs on Opus with medium
reasoning (`--model opus --effort medium`): Sonnet often misjudges there. Sonnet is for helper sessions and subagents
the owner need not be in. A skill may name its own exception.

## Another project

An edit in another project's repository that runs no code goes to the `other-repo-editor` helper.

## The owner's PC

Before naming a cause on the PC (low memory, a full disk, a killed process) or asking the owner to close programs for
it, read the notes in `C:/Users/korov/MyRepositories/MyPC/docs/`.

## Clipboard

Before putting anything on the clipboard, read `C:/Users/korov/.claude/docs/tools.md`.
