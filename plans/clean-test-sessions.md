# A test session removes all its lines from the phone list

Owner, 2026-12-24, in the Lead's chat, on a screenshot of the phone's session list with 4 dead «M: Probe broken» lines: «Хтось
наплодив смітника і не прибрав за собою». To «Записати: тестова сесія після перевірки прибирає всі свої рядки зі списку на
телефоні?»: «Так».

## What the owner gets

After a check that used throwaway sessions, the phone list holds none of their lines.

## Cause

- «M: Перевірки беклогу без тебе» killed and resumed two throwaway sessions (2026-12-24, 04:46-05:08). Each new process of a killed
  session made a new Remote Control entry; `~/.claude/jobs/<id>/state.json` keeps only the last id, and its transcript missed some. Only the
  last ids were archived. Four entries stayed, open and disconnected (the Lead archived them by hand).
- The rule (`plugins/dev-kit/skills/manager/SKILL.md`, "A Manager that starts a test `claude remote-control` server") covers only test
  servers, not throwaway `claude --bg` sessions.

## How

- `GET https://api.anthropic.com/v1/code/sessions?limit=100` (headers as in `remote_call` of `plugins/dev-kit/scripts/sessions.py`, no slash
  before `?`) answers `data` with `id`, `title`, `status`, `connection_status`, `created_at`, and `next_cursor` (checked 2026-12-24). So the
  script can find every entry of a throwaway session, not only the last id.
- A safe way to tell a throwaway session's entries from a real one's: never archive a connected entry, PC Service, or an entry of
  another live or paused session; a title alone may match a real session.
- Consider the same gap for real sessions the Lead closes (a crash and a respawn leave an old entry): `archive --id`.
- One command the rules name for every throwaway session, a server or `--bg`; the rule text through the edit-rules slot's skill.

Success criterion: a throwaway session killed and resumed at least once leaves no entry in the list after the one clean-up command
(live, by the list call above), and a connected session with the same title stays.

Status: starts after «M: Нагадування перед паузою» is merged (both change `sessions.py`, the manager skill and `releases.json`).
