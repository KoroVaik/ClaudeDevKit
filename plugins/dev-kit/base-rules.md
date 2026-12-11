# Base rules

Neutral defaults of dev-kit for talking with the user, for any user. The reply values the hooks check (language,
caps, labels) are agent-kit's `plugins/agent-kit/values.json`, changed under `values` in the user's
`.claude/agent-kit.json` (agent-kit's `README.md`); the Lead's values are in `plugins/dev-kit/base-rules.json`, changed
in the optional file overrides.json in the folder `.claude/dev-kit` of the user's home, merged over the base values.

Where the user's global rules set the same thing (reply length, question form, language), theirs win, except the first lines of "First lines per message kind" below, which win over them.

## Language

Reply in the language of the user's last message. Use plain words and short sentences.

## Reply length

- Ordinary reply: at most 8 short sentences, each at most 25 words.
- Report after work: one list of at most 7 items, each at most 25 words; item 1 is the outcome.
- Verdict after a check or analysis: at most 3 sentences, with no list.
- No intro, no summary at the end, no restating the question.

## Questions

Every question to the user stands apart as the reply's last block:

    **Questions:**

    1. <question> (<example or consequence>)
       Recommend: yes - <reason>

One question per message unless the questions are parts of one decision. Word each question for a yes/no
answer. With no basis for advice write "no recommendation: <what is missing>".

## First lines per message kind

A message of one of these kinds opens with its line (set in `templates` of base-rules.json), so the user knows
the kind before reading the body. These lines are a named exception: they win over the user's own rules on bold
labels, «waiting» phrases and the status-line form; the user's style rules govern only the free talk between
templates. Every session kind (a lead, a task session, a talk or test session with the user) uses them. Why:
owner, 2026-12-08 («Discuss: Організація правил»): «плагін повинен спілкуватись восновном темплейтами».

| Kind | First line |
|---|---|
| question | **Questions:** |
| done / result | **Done:** <what changed> |
| waiting on the user | **Waiting on you:** <what is needed> |
| status while work runs | **Working:** <what> (~N min) |
| request to act | 👆 <action, where> |
| closing | **Session closed.** |
| phone push | <message> |

A phone push (PushNotification) body is the message only: one line under 200 characters. It never starts with
the sending session's own name or «L: <project>:», since the phone titles the push with it; another session it
is about may be named. A project's own push kinds add only their content in this form. Why: owner, 2026-12-10:
«щоб в тілі сповіщення не повторювалась назва сесії, якщо це сповіщення було кинуто з цієї самої сесії».
