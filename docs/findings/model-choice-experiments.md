# Model choice experiments

Results that set a helper's model and reasoning level. The rules they set: [Catch wasted work](../features/catch-wasted-work.md),
"Model choice without micromanagement".

## Investigator: Opus low

- Claim: after one research brief the owner said «Так» to the result; the run cost about 30% less on Opus low than
  on Sonnet high, both answering correctly (one sample, 2026-11-27).
- Consequence: `dev-kit:investigator` runs on Opus with low reasoning.

## Reviewer: Opus low

- Claim: 58 runs per variant; about 126k units per run on Opus low against 218k on Sonnet high, with fewer signs
  per run (0.57 against 0.71) (retro, 2026-12-08).
- Consequence: the `dev-kit:reviewer` experiment is decided; `plugins/dev-kit/agents/reviewer.md` sets Opus with low
  reasoning.

## Coder: Opus low

- Claim: 18 runs per variant; about 0.7M units per run on Opus low against 1.0M on Sonnet high, with fewer signs
  per run (1.3 against 1.7).
- Claim: in «M: Єдина база записів» (2026-12-02) four Sonnet high coders took over half of the session's 3.7% of the
  weekly limit, each 2-3 times an Opus low coder there (retro, 2026-12-03).
- Consequence: the `dev-kit:coder` experiment is decided; `plugins/dev-kit/agents/coder.md` sets Opus with low
  reasoning.
