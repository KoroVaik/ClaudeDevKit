# Names that say what each part is: the watcher is not Pult

Status: talk running in «Discuss: Назви частин Pult» (started 2026-12-05).

Source: BACKLOG.md entry «Names that say what each part is: the watcher is not Pult».

Owner's words (2026-12-04, «Discuss: Скринька для повідомлень між сесіями»): «Мені не подобається, що пульт в
черговий раз фігурує як якийсь суперменеджер, а не точка доступу для телефону», «чому ти його називаєш пультом,
якщо це наглядач або watchdog», «заведи backlog item на те, щоб зробити адекватний неймінг».
Owner, 2026-12-05, to the Lead: «Давай обговоримо спочатку ці назви пульта.»

Success criterion: the owner approves a list of new names (the watcher script, its logs and event lines, any other
`pult` part that is not the phone hub) and whether the watcher moves out of the `pult` plugin; written in the
«Owner's approval» section below, detailed enough for a Manager to rename everything with no further questions.

Cheapest first look: `rg -n "Pult (server )?watcher"` over the repo lists every place that names the watcher «Pult».

## Owner's approval

(not yet)
