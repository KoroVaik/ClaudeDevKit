# A long Unity run in a helper does not wake the session that waits for it

From the retro (item `unity-kit/operator-background-waits`; each commit of this task carries the trailer line `Retro-Item: unity-kit/operator-background-waits`).
Goal it serves: `docs/product.md`, «Поточна ціль»: the same work for less of the limit.

## What is known

- 2026-12-25, Prishch sessions: 22 interim waiting notices woke 10 sessions, 21 of them gave an empty answer (about 1.4-1.9M units).
- 24 of 58 runs of `unity-kit:unity-operator` took 180-600 s, 14 longer.
- The first fix (a run under 10 minutes in the foreground with a Bash timeout of 600000) was rejected by the approver: the host moves a subagent's
  foreground command to the background at about 180 s. The agent's file still says «one blocking wait».
- The helper then ends its turn while its command runs, so the host sends its owner a notice that is no result. This is the assumed chain: check it first.

## Work

1. Find in past transcripts (Prishch sessions since 2026-12-20, their helper files) what really happens in a run over 180 s: what the helper gets, when its turn ends,
   what the owner session gets and what it costs. Read `plugins/dev-kit/claude-facts.md` on helpers and background commands first. A new fact about the host goes to `dev-kit:facts-keeper`.
2. Change unity-kit so that the session gets one notice, with the result. The way is the Manager's choice from what step 1 shows (for example the helper waits in
   blocking calls shorter than the host's limit). No loosening of a guard.
3. No Unity run of our own: the owner's yes for one is not given, and the editor in Prishch waits for a licence sign-in. Try the waiting with a harmless long command in place of Unity.

## Success criterion

- In a trial with a stand-in command of over 4 minutes the owner session is woken once, by the result.
- «Check» below says what L: Prishch reads in the helper's record at its next usual long run.

## Check

(The Manager writes it.)

## State

Spend: none yet.
