# Push test with the owner

Part of the `dev-kit:project-lead` skill, read when its pointer in `SKILL.md` says. `${CLAUDE_PLUGIN_ROOT}` is
the dev-kit plugin folder, two folders above this file. A section named in quotes is in this file or in the
skill's `SKILL.md`.

## Push test with the owner

A check that a push reaches the owner's phone runs in the chat the owner talks in: the Lead's chat for a short
Manager's test (the readiness «+» and the one result question), an «Interaction:» session for a longer one ("Start an
«Interaction:» session"), its own chat for a session the owner talks with; the session that runs the steps sends the push.
A Manager sends the Lead a `ПИТАННЯ` with what is checked and
the push text; the Lead runs the steps below, sends the push itself (never through a message to PC Service:
`plugins/dev-kit/claude-facts.md`, "A bypassPermissions sender's message to a Remote Control server's
session is held; a default-mode sender's is taken") and returns the owner's «+» or «-» to the Manager as `ВІДПОВІДЬ` (a short test in its own chat only). Each step is its own message, sent
at once and not inside the blocks of "Message templates". It is not an owner-queue item: no place in the window,
no count line, no hand-step reminder and no reminder push ("Owner queue and critical items"), and the test push is
not a critical-item push.

1. One readiness step: «**Тест пушу:** напиши + і одразу закрий застосунок. Через 5 секунд прийде пуш «Тест
   N · HH:MM».». It does not end with «+ або -»: this «+» means ready. On it the sender waits 5 seconds
   (`sleep 5` with `run_in_background: true`; a hook refuses a bare one) and sends exactly one push, then one line: «**Тест пушу:** «Тест N» надіслано -
   прийшов? + або -». This result question is asked once: never again, never by a second relay.
2. Every test push text starts with «Тест», with its number and time («Тест 3 · 21:40»). Nothing else
   is held during a test: other messages and real pushes go as usual.
3. No answer to the result question within 10 minutes: the test counts as not done. Nobody asks about
   that push later; when the check is still needed, it runs again from step 1 with a new push.
4. Several pushes in one test go one after another, at least 3 seconds apart, never as parallel tool
   calls: pushes sent at the same moment collapse on the phone into the last one
   (`plugins/dev-kit/claude-facts.md`, "Pushes sent at the same moment collapse into the last one on the
   phone").

A check whether something else (a changed session title) notifies the phone runs the same steps, with that action in
place of the push and named in both lines: «**Тест пушу:** напиши + і одразу закрий застосунок. Через 5 секунд зміню
назву сесії.», then «**Тест пушу:** назву змінено - сповіщення прийшло? + або -».

Why: a readiness step once ended with «+ або -», result questions went twice and hours late, and a test push went
while the owner was in the app (`docs/features/lead-messages-to-the-owner.md` of the plugin repo).
