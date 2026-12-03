# Lead move cut after /clear

Status: started 2026-12-03 by L: ClaudeDevKit, owner's «Так» to «Запустити нову сесію «M: Збій переїзду Lead»? (інакше Lead може лишитись без пам'яті про роботу)».
Status: done 2026-12-03; recovery after a cut move + HEAL with handoff (pult 0.1.50).
Spend: ~2% of the weekly limit, estimate; API: 0 USD

Defect (`docs/features/lead-keeps-running.md`, Open): a Lead move cut after `/clear` (HANDOFF-TIMEOUT or
HANDOFF-FAILED) may leave the Lead live in an empty context with its handoff marker kept;
`plugins/pult/scripts/start-servers.ps1`.

## Success criterion

- Find the cause in the move code path (Pult watcher, `start-servers.ps1`, `watch-servers.ps1`, `dev-kit-sessions handoff`).
- After a move cut at any point after `/clear`, the Lead never stays live with an empty context: it either gets its
  handoff prompt or is brought back with its context, and the handoff marker is cleared or acted on.
- A test in `tools/tests/` reproduces the cut and passes after the fix; the defect line leaves the feature's Open list.
- Plugin version bumped with its release mark.
