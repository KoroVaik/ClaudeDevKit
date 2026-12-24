# Python and files on Windows

Read on demand from agent-kit's rules ("Windows tools"). agent-kit's Windows hooks refuse a command that breaks these.

- Run Python as `python -X utf8 ...`: without it the console crashes printing non-Latin text. Add `-I` only when the
  script imports nothing beside it: `-I` hides the script's own folder from imports.
- Write a file with the Write tool, never a large `cat > file <<'EOF'` heredoc in the shell (it fails with "unexpected
  EOF while looking for matching quote"; the hook saves one with a quoted delimiter by moving its body into a file, and
  refuses the rest).
- Keep scratch files in the job's tmp folder (`$CLAUDE_JOB_DIR/tmp`) as a `C:/` path, never `/tmp`: Git Bash's `/tmp`
  and Python's `/tmp` are different folders.
- Never use the `timeout` utility to limit a command; use the tool's own time limit.
- Delete files by a literal absolute path, never with a glob or a variable path: Claude Code asks for permission for
  such a delete even in bypassPermissions. For many files use `find <absolute dir> -maxdepth 1 -name '<pattern>' -delete`.
