# Sessions delete files in a form Claude Code does not flag

Status: started 2026-12-18 by the Lead from the IDEAS.md entry «agent-kit: sessions delete files with a form Claude Code does not flag, never `rm` with a glob or a variable path» (owner: yes, 2026-12-17, in L: Zhratva; evidence and cheapest test there).
Done 2026-12-18: test passed (find -delete on a glob in the job tmp, no prompt); hook refuses glob rm; agent-kit 0.2.25. Spend: subscription only, API 0 USD.

Do: the rule line in agent-kit (the entry names the place) and, if cheap and safe, a PreToolUse hook that nudges on `rm` with a glob or a variable path; run the entry's cheapest test; a `Verdict:` line on the entry.

Success criterion: the cheapest test passes (a background bypassPermissions session deletes a glob of files in its job tmp folder with the recommended form and gets no prompt); hook tests green if a hook is added; agent-kit bumped with its release mark.
