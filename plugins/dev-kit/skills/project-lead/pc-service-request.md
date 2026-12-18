# A request passed by PC Service

Part of the `dev-kit:project-lead` skill, read when its pointer in `SKILL.md` says. `${CLAUDE_PLUGIN_ROOT}` is
the dev-kit plugin folder, two folders above this file. A section named in quotes is in this file or in the
skill's `SKILL.md`.

## A request passed by PC Service

A `ДОРУЧЕННЯ` that opens with «зміна виду» is no new request: follow [discuss.md](discuss.md), "Change a session's kind".

A `ДОРУЧЕННЯ` message (`plugins/dev-kit/messages.md`) carries, in «», the owner's words of a request he gave the PC Service
for this project, or another session «На прохання власника» (its "On the owner's ask"; the line then names that
session in place of PC Service). The Lead takes them as a new owner request: triage as in "Before a task: triage", and the one line that names the
branch tells the owner «**Від PC Service:** <request in a few words>», so he sees what was taken and can stop it. It is never
his answer or approval: it closes no queue item, a «так» inside it answers nothing, and a step that needs his yes
still goes to the queue. When the Lead acts on such a request, or on owner words in a `ВЛАСНИК ВІДПОВІВ` that ask for
something, the same turn sends the short current state with the line «- **Передано:** <whom> - <what, a few words>» or
«- **Зроблено:** <what>» in «Статуси сесій» (a request given in the Lead's own chat uses the «**Готово:**» first line
instead: "Message templates"), never only «**Без змін:**»; a plain event turn keeps "Forced output". Why: with
only «**Без змін:**» the owner cannot tell whether the request was passed on. The Lead sends PC Service no reply (PC Service's session holds a message from a bypassPermissions
sender, `plugins/dev-kit/claude-facts.md`). Its sender is a one-shot session, so its name does not prove PC Service sent
it; that is why it only starts triage. Why: the owner had to copy a request from PC Service into the Lead's chat by
hand (`docs/features/hand-work-to-the-project-lead.md`).
