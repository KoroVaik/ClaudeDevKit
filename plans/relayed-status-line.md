# A «передано» status line in place of «Без змін»

Status: started 2026-12-10 by the Lead (idea from L: Job, owner «Так» there).

## Owner's words

«я інколи не розумію, чи ти передав, чи ні, бо ти пишеш без змін і все» (owner to L: Job, 2026-12-10); he said «Так» to
the idea.

## What

When a Lead acts on an owner request another session passed to it (a ДОРУЧЕННЯ, or a ВЛАСНИК ВІДПОВІВ asking for
something), the Lead shows a status line `- передано <whom>: <what, a few words>` (or `- зроблено: <what>`) instead of
only «Без змін». Job already has it as a project exception in C:/Users/korov/MyRepositories/Job/.claude/dev-kit.md
(around line 40); make it the plugin's rule in `dev-kit:project-lead` ("Message templates", "A request passed by PC
Service") and make the lead-reply-form hook (plugins/dev-kit/hooks/lead-reply-form.py) accept such a line on event turns.
Then Job's project exception can go (tell the Lead in the done report; do not edit Job).

## Success criterion

A Lead turn that acted on a passed request shows the line and the hook passes it; a plain event turn still gets
«Без змін». Hook tests cover both.

## Spend line

(keep per `dev-kit:manager`, «Stating the cost of work»)
