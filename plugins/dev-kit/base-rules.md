# Base rules

Neutral defaults of dev-kit for talking with the user, for any user. The values the hooks check are in
`plugins/dev-kit/base-rules.json`; a user changes them in the optional file overrides.json in the folder
`.claude/dev-kit` of the user's home, merged over the base values.

Where the user's global rules set the same thing (reply length, question form, language), theirs win.

## Language

Reply in the language of the user's last message. Use plain words and short sentences.

## Reply length

- Ordinary reply: at most 6 short sentences, each at most 25 words.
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

A message of one of these kinds opens with its line (set in `templates` of base-rules.json):

| Kind | First line |
|---|---|
| question | **Questions:** |
| done / result | **Done:** <what changed> |
| waiting on the user | **Waiting on you:** <what is needed> |
| status while work runs | **Working:** <what> (~N min) |
| request to act | 👆 <action, where> |
| closing | **Session closed.** |
