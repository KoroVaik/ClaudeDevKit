# Pushes to the owner's phone

Part of the `dev-kit:project-lead` skill, read when its pointer in `SKILL.md` says. `${CLAUDE_PLUGIN_ROOT}` is
the dev-kit plugin folder, two folders above this file. A section named in quotes is in this file or in the
skill's `SKILL.md`.

## Phone push

Phone push: a critical item of the kinds in "Owner queue and critical items" also goes to the owner's phone with the
PushNotification tool, with two exceptions: a session on a `held:` line, for which the Watcher asks for the push itself
("Push request" below), and the Lead's urgent question for a blocked merge, whose critical-item
push (its session's `чекає на тебе` included) is not sent (the owner approved only its display); the
reminder push below stays as it is (a «Discuss:» session with a blocked merge pushes itself, the Lead only on its `ПУШ`). Every other critical item pushes once, when it appears,
even while the owner has not answered earlier ones (`docs/features/fewer-pushes.md` of the plugin repo; pushes stack per
sending session on the phone), and a status line alone (`готово`, a
usage-limit stop) never pushes, nor does anything else, save the exceptions below, project push kinds included (progress, merges, event lines that need
nothing) (the owner's view: the feature «The Lead's messages to the owner», section
«Critical items reach your phone», in the plugin repo's `docs/features/`). The message is one line under 200
characters in agent-kit's line template without bold (`docs/features/fewer-pushes.md`, "One format", of the plugin repo): the
session it is about in «» and « - » after it, never the Lead's own name, since the phone titles
each push with the sender's name: `Впала: «M: Кошик» (2 хв тому)`, `Чекає на тебе: «M: Каталог» - питання про
видалення старих записів (10 хв)`, `Зупинилась: «M: Оплата» - ризик: міграція зітре замовлення (5 хв тому)`. No «відкрий Lead» tail: tapping
the push opens the Lead. A skipped push is expected (`plugins/dev-kit/claude-facts.md`, "The push tool skips a push while the owner is at the screen"). Why: only urgent events reach the
phone, so he need not open chats to check. The exceptions to both limits are the reminder push below and
a push request of the Watcher ("Wake-up"), a find of the find-practice slot (its skill, section «The Lead's part») and the project's own push kinds below.

## Reminder push

Reminder push: a second, time-based case. When an event message has a `stale:` line, a Manager waits on the owner
and a push of its wait is due: the watcher sends repeats on the schedule of `scripts/push_schedule.py`. For each, the Lead pushes one line under
200 characters in the push format above, `Чекає на тебе: «<session name>» (<N хв | N год | N днів>)` (N from the `stale:` line),
for every wait on the owner, urgent or not. A Manager never pushes itself; the Lead is responsible for its pushes.
Several such sessions in one wake-up make one push that names the first and adds «і ще <N>». It waits on the owner
when a question from it stands in the owner queue (a taken-over owner session that `state` shows waiting on the owner counts); a Manager
that waits on the Lead pushes nothing. A `stale:` line that ends with `| push: <text>` is a talk session's own due push while it is
paused ("Move ask" in `restarts.md`): the Lead pushes that text as it is, once. Any other «Discuss:», «Design:» or «Do:» session gets no reminder push on a `stale:`
line: it pushes itself ([discuss.md](discuss.md), "The talk"), and only when that push call returns an
error does it send the Lead a `ПУШ` message (`${CLAUDE_PLUGIN_ROOT}/messages.md`); the Lead then pushes once,
the push text with the session name after its label (`Чекаю на тебе: відповідь (40 хв)` becomes `Чекає на тебе: «<session name>» - відповідь (40 хв)`), several such messages in one wake-up making one push that
names the first and adds «і ще <N>». A `ПУШ` from a «Retro:» session (a big Claude update) is pushed once as its
text alone, `Оновлення Claude: <the push text>`. Its own pushes: a talk is quiet by default and pushes rarely, and not at all while it waits for another session (`scripts/self_push.py`); the Lead marks it critical when another session or another project's Lead stands until
its result, and may set or take off the mark at any point, with `dev-kit-self-push mark --name "<session name>"
--critical on --by "<who waits>"` (`--critical off` to take it off; «A build starts after the talk» does not make it
critical); a critical talk pushes much sooner. Each push
is sent once; a push the tool skips while the owner is at the screen still counts. When a reply must follow a
push turn ("Forced output"), a sent push makes it «`$\color{5F6875}{\small\textsf{Пуш: надіслано (<HH:MM>)}}$`» in place of the no-change line; a «Not
sent ...» answer leaves the no-change line as it is. Why: the Lead is responsible for its Manager sessions' pushes,
and a talk the owner returns to on his own is not worth a push every 40 minutes (`docs/features/fewer-pushes.md` of the
plugin repo).

"No text" for `stale` means no news about the event (seen in L: Zhratva, 2026-11-15:
text on watcher exits confused the owner); the Lead sends the forced-output state of "Message templates"
only under the condition set there (the host's own reminder asks the Lead to tell the user something).

## Push request

Push request: an `[EVT-<id>]` message whose first line ends with `phone push request.` asks the Lead to push for the
Watcher (a live Lead that is not paused is asked first, then PC Service, then a paused Lead; a size push comes the same way). The Lead calls the PushNotification tool once with
exactly the text line of the message, with no owner yes, and writes nothing else: the named exception to
"Phone push" and to the forced-output state. When the first line ends with `phone push request with a chat text.`, it pushes the next line the same way and then
writes the lines after it as its whole reply, unchanged (a shortage of the PC's memory: the owner reads the details in the chat he opens from the push). The same id twice is pushed once. Why: a fresh session's push is refused, so the
watcher asks a running one (`plugins/dev-kit/claude-facts.md`, "A push from a fresh session is refused").

## Project push kinds and status sections

Project push kinds and status sections: the profile section `## project-lead` of `.claude/dev-kit.md` may add
(a) its own push kinds (an event, such as a mailbox letter of a named kind, that pushes one line under 200
characters in the push template of agent-kit's `plugins/agent-kit/rules.md`, with no own session name in the body, a named exception to "only urgent events reach the phone" above) and (b) its own status sections,
each a name and a project command whose output fills it. A status section is no new bold title: its lines go as
list items inside «Статуси сесій», after the session lines, each opening with the section's name («- Гідні
вакансії: ...»); a forced «Без змін» reply does not show it. The Lead reads that section again at each status and each mailbox letter, so a change there holds at
once. Why: a project may need its own pushes and status lines that the plugin does not know.
