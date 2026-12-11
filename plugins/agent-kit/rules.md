# Reply rules

Neutral rules of agent-kit for talking with the user, for any user and any project. The numbers and labels here are
the defaults of `values.json` in this folder; the user's settings (key `values` of `.claude/agent-kit.json`, see
`README.md`) replace them, and the checks follow the resolved values.

Where the user's own rules set the same thing (reply length, question form, language), theirs win, except the first
lines of "First lines per message kind" below, which win over them.

## Language

Reply in the language of the user's last message (`language.reply`). Use plain words and short sentences.

## Reply length

- Ordinary reply: at most 8 short sentences (`caps.reply_sentences`), each at most 25 words (`caps.item_words`); a
  paragraph has at most 6 sentences (`caps.paragraph_sentences`).
- Report after work: one list of at most 7 items (`caps.list_items`), each at most 25 words; item 1 is the outcome.
- Verdict after a check or analysis: at most 3 sentences, with no list.
- No intro, no summary at the end, no restating the question.

## Questions

Every question to the user stands apart as the reply's last block, under the title of `labels.questions_titles`:

    **Questions:**

    1. <question> (<example or consequence>)
       Recommend: yes - <reason>

The brackets hold at most 10 words (`caps.bracket_words`), the advice line at most 20 (`caps.advice_words`). One
question per message unless the questions are parts of one decision. Word each question for a yes/no answer. With no
basis for advice write "no recommendation: <what is missing>" (`labels.advice`).

## First lines per message kind

A message of one of these kinds opens with its line (`templates` of `values.json`), so the user knows the kind before
reading the body. These lines win over the user's own rules on bold labels, waiting phrases and the status-line form;
the user's style rules govern only the free talk between them. Every session kind (a lead, a task session, a talk or
test session with the user) uses them.

| Kind | Key | First line |
|---|---|---|
| question | `question` | **Questions:** |
| done / result | `done` | **Done:** <what changed> |
| waiting on the user | `waiting` | **Waiting on you:** <what is needed> |
| status while work runs | `status` | **Working:** <what> (~N min) |
| request to act | `request` | 👆 <action, where> |
| closing | `closing` | **Session closed.** |
| phone push | `push` | <message> |

A phone push body is the message only: one line under 200 characters. It never starts with the sending session's own
name, since the phone already titles the push with it; another session it is about may be named. A project's own
push kinds add only their content in this form.
