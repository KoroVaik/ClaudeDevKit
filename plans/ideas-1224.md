# Six approved rule ideas of 2026-12-24

Status: started 2026-12-25 by the Lead.

Goal: build the six entries of [IDEAS.md](../IDEAS.md) that have no `Verdict:` line. The owner approved each idea on
2026-12-24 (each entry says so and quotes his words): do not ask him again.

1. A named cause must explain everything the user reported
2. A mix of pictures the owner saw is judged by eye before it goes out
3. A question with a known answer is not asked, and the rest go on one concrete example
4. A shot sent to the owner is checked to show the thing its message talks about
5. The next item on another screen waits for the «так» to the one on the table
6. A question about a look shows both pictures: as it is now and as proposed

Items 4 and 5 change the same section («Two messages per item» of `design.md`); items 3 and 6 both change the
question-reader: word each pair together, with no clash and no repeat.

## Success criterion

- Each rule stands in the place its entry names (or a better one, with the reason here) and covers the whole cause, with no
  project's dishes or screens in the text.
- The cheapest test of each entry is run as a replay, and its result is written here; a test not run is named as not run.
- The six entries are gone from IDEAS.md; the two older ones with a verdict stay.
- The repository's checks and tests pass; plugin versions and release marks are set as the profile says.

## Results

Homes, where they differ from the entry:
- Idea 2 also reaches `web-kit:designer` (subject "asked by pictures") and `web-kit:visual-check`: the check-look slot led nowhere otherwise.
- Idea 3 also reaches the Lead's reader check (`project-lead/SKILL.md`); a question that asks a consent a rule requires is still shown.
- Idea 5: the «так» that closes a screen is one that it stays as it is, asked with its latest shot; when only other screens are left, the session asks that.

Replays (a helper judged the real talk parts against the new text; no live session was run):
- 1 cause, 2 mix, 4 empty shot, 5 second screen, 5 «так» to another question, 6 one picture: all covered; 1, 2 and 5 judged again after
  the wording was tightened, 4 and 6 not repeated.
- 3, the question-reader run on the two real questions: the first came back `загальне`, the second `вже вирішено`. Controls: a rule question
  is not called general, a question with both pictures passes, one with only the present picture is sent back.
- Known limit: the reader still asks for pictures on some questions with no look in them (a release to прод, how a list behaves), against its text. It
  costs a needless drawing, not a wrong answer.

## Spend

Spend: ~0.2% of the weekly limit, estimate; API: 0 USD
