# Defect: the idle-move line puts --project after the subcommand

Status: done 2026-12-10 (pc-kit 0.1.64). Fix: $MoveLine has {P} before the subcommand, Get-MoveLine fills it; built line checked, sessions.py parses it.
Spend: subscription only, no API.

The watcher's MOVE idle line (`plugins/pc-kit/scripts/watch-servers.ps1:453`, filled by `Get-MoveArgs`, line 2095) tells a session to run `dev-kit-sessions handoff save --project <folder> ... --go`. `--project` is a top-level option of `sessions.py` (line 2470), so after the subcommand it fails with exit 2. Found by L: ClaudeDevKit on its own idle move (2026-12-10).

Success criterion: the line the watcher sends gives commands that run (`dev-kit-sessions --project <folder> handoff save [--session <id>] --file <f> --go` and the same for `handoff refuse`), shown by a test or a dry run of the built line; or `sessions.py` accepts `--project` after the subcommand too, whichever is the smaller safe fix.

Release: bump pc-kit (and dev-kit if touched) with a routine mark.
