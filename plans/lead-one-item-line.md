# Lead: no closing question under a one-item no-change line

Source: «Retro: ClaudeDevKit», 2026-12-06 21:21, task line: «прибрати форму «Приймаєш мою пораду?» у project-lead/SKILL.md:95-96» (retro item lead-message-form, handed).

## Task

In `plugins/dev-kit/skills/project-lead/SKILL.md`, "Forced output", the no-change state with a question open
ends with «Приймаєш мої поради до обох?» (two items) or «Приймаєш мою пораду?» (one item). "The question
window" says a one-item window has no closing line. Remove the one-item closing form so both places agree
(decide what the one-item no-change state then shows; read the retro item's record via `rules-kit list` for
its evidence). Update every place that states or checks it: the Lead reply-form Stop hook and its tests, `dev-kit-sessions unchanged`
if it prints the form, `docs/features/lead-messages-to-the-owner.md`. Bump dev-kit with its release mark.

## Success criterion

No rule, hook or doc names «Приймаєш мою пораду?» as a Lead line; the hook's tests pass; lint passes.

## Status

Started 2026-12-06.
