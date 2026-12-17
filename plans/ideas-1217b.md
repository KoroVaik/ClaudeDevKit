# Two plugin ideas: discovery-round view on mechanisms, mistake-form hook asks only the missing lines

Status: started 2026-12-17 by the Lead. Both entries are in IDEAS.md with the owner's yes recorded there
(«discovery-round: the session's own view also covers an idea about how a mechanism works»,
«agent-kit: the mistake-form hook asks for only the missing lines, not a resend of the reply").

Owner's words: see each IDEAS.md entry («Не біси мене своєю наївністю...»; «Нащо ти наспамив мені з тексту одно і то ж?», «Давай все прав.»).

Do: both edits as the entries say (the rule edits through `rules-kit:edit-rules`), version bumps with release
marks for dev-kit and agent-kit, a `Verdict:` line (done, with the version) on both IDEAS.md entries.

Success criterion: each entry's cheapest test passes (the hook test replays a reply that admits a mistake with
no mistake line, and the hook's text asks only for the missing lines); hook tests green.

Done 2026-12-17: hook text and Process mistakes ask only for the missing lines (test added, green); discovery-round step 4 covers mechanism ideas. agent-kit 0.2.21, dev-kit 0.1.270. Spend: subscription only, API 0 USD.
