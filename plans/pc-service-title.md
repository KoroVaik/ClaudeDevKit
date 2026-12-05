# The phone still shows «Pult» instead of «PC Service»

Status: building in «M: Назва PC Service на телефоні» (started 2026-12-05).

Owner, 2026-12-05: a phone screenshot of the Claude app session list after the change-over shows «Pult» (RosPC) and
no «PC Service». plans/pult-session-name.md, «Owner's approval», step 5: the phone session list must show «PC Service».

Found by the Lead (checked): the running server is
`claude.exe remote-control --continue --name "PC Service" --permission-mode bypassPermissions --remote-control-session-name-prefix "PC Service"`
(started by plugins/pc-kit/scripts/start-servers.ps1 in the change-over). Hypothesis, not checked: `--continue` resumes the
old hub conversation, which keeps its title «Pult» in the phone list.

Success criterion: the phone session list shows «PC Service» for the hub and no live «Pult»; the fix lives in
pc-kit (start-servers.ps1 or the servers.psd1 entry), so a logon start gives the same name. Find the cause first
(claude-facts.md, Claude Code docs, `claude remote-control --help`); restarting the hub server needs the Lead's yes
(it stops PC Service for a moment). The final phone check is the owner's: ask the Lead to ask him.
