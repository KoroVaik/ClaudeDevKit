# Keep replies within the word caps

Epic: [Run a task through the process](../epics/run-a-task.md)

## Purpose
You read short replies: every list item and every sentence fits the word caps of agent-kit's rules («Reply style»),
with your own numbers from `agent-kit.json`. Agents kept breaking them, so a check at the end of each turn counts the
words after the agent too; the rules still tell agents to count by hand before sending.

## Rules
### What is counted
Only the turn's final reply. A list item has at most 15 words, all its sentences together; a question in «**Питання:**» may add a bracket of
at most 6 words; its advice line, «(бо ...)» or «(раджу так, бо ...)», has at most 12 words. A paragraph has at most 5 sentences, each
at most 15 words. The whole reply has at most 5 list items and at most 5 sentences outside a list; with
`### ` blocks (one per question you asked) these caps count per block, and «**Питання:**» is not counted in
them; nor are the questions under «**Питання: <тема>**», the title that stands for it in a reply that also proposes a
rule edit. A name or path is one word. Code blocks, quotes, tables, headings, bold titles and launch lines are
not counted, nor is the numbered list of the turn's picture captions (an item that repeats the caption of a picture
the agent sent you in that turn).

Why of the whole-reply caps: Zhratva retro, 2026-12-06: «Discuss:» replies of 100-160 words passed the check,
since each line kept its cap.

### What is not checked
A Lead's message in its own template form (statuses and the question window), a Lead's turn woken by a session or an
event (that form has its own check, [The Lead's messages to the owner](lead-messages-to-the-owner.md)), and the
background «Retro:» and «Docs:» sessions.

### A miss
You already saw the reply, so it is not sent again and the turn ends as usual. The agent gets one note with your next
message and keeps the caps in its next reply. A reply the rules allow to be longer (a deliverable, a draft shown word
for word) passes on the agent's own word. The note comes once per miss.
Why: retro of ClaudeDevKit, 2026-12-03 (item talk-long-item). The note does not hold the turn open, because a held turn
makes agents run empty commands and then write a filler line to close it (retro item word-caps-noop-loop).
The line «Count the words of every item and question before sending» stays in agent-kit's rules beside the hook. Why: Lead,
2026-12-03: the note comes only after a reply is sent, the line prevents a miss before it.

## Acceptance criteria
- A reply with a list item over 15 words ends its turn as usual; your next message brings the agent one note.
- The next reply keeps the caps: no note comes, and a pending note is dropped.
- A Lead's reply in its template form, or a «Retro:» or «Docs:» session's reply, gets no note.
- Code blocks, quotes, tables and headings in a reply are not counted.
- A reply with 6 list items, or 6 sentences outside lists, gets a note; a question batch of any size does not.

## Built in
`plugins/agent-kit/hooks/word-caps.py` (a Stop hook that saves the note, and a UserPromptSubmit hook that gives it), `plugins/dev-kit/hooks/word-caps.py` (the lead part), tests in `tools/tests/test_word_caps.py`.
