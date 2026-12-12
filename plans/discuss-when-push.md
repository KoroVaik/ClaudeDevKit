# Discuss: when sessions send phone pushes

Status: built 2026-12-11 (dev-kit 0.1.233: push_schedule.py, self_push.py marks, sessions.py stale schedule, project-lead rules); next: the Lead merges.
Spend: ~3% of the weekly limit, estimate; API: 0 USD

## Owner's words (2026-12-11, Lead chat)

«Напомни, по яким причинам ми шлемо push-нотифікації. Створи про це. Discussion треба обговорити, коли ми шлемо
нотифікації. Зараз є проблема, що шлються нотифікації, навіть коли контекст там біля 100 тисяч токенів, це не є
терміновим для дискашена про навчання, куди я регулярно і так повертаюся.»

## Pushes today (from plugins/dev-kit/skills/project-lead/SKILL.md, «Owner queue and critical items» and «Wake-up»)

1. Lead, critical item: a session cannot go on without the owner, a session crashed, a risk to data or money; once
   when the queue goes from no question to one.
2. Lead, reminder push: a session waits on the owner; first only under 60 min of the wait (to save the session's
   prompt cache), repeat every 10 h for an urgent wait, never 23:00-08:00 (dev-kit 0.1.225, 2026-12-11).
3. «Discuss:» and «Interaction:» self-push: 40 min after the session's last reply with no owner message, one push
   «чекаю на тебе» (the cache lives about 1 h; docs/features/fewer-pushes.md).
4. Watcher push requests (a failed move, a schedule missed and similar).
5. Project push kinds from a profile (for example Job's worthy vacancies).

## The problem he names

Pushes come even for a talk he returns to anyway (the learning talk in Job), where the cache saving is not urgent;
the context there is about 100k tokens.

## Open for the talk

Which pushes stay, for which sessions, by what rule (urgency, cost of a cold cache, the owner's own habit of
returning), and how a session knows. Not agreed yet.

## Talk log

- 2026-12-11: agreed: a talk the owner returns to on his own sends no «чекаю на тебе» self-push. Owner: «Звісно,
  що таки не треба силати, але потрібно якось визначити, як визначати такі розмови.» Open: how such a talk is
  marked. Today the self-push picks sessions only by the title prefix «Discuss:»/«Interaction:»
  (plugins/dev-kit/scripts/self_push.py, is_discussion); no per-session off switch; context size is not used.
- Weak spot to raise after: the Lead's critical push fires only when the queue goes from empty to one; a later
  crash or urgent question pushes nothing until the owner writes.
- 2026-12-11: agreed (owner «окей»): the self-push depends on criteria. A talk whose result something waits on (a
  build, another session) keeps the 40-minute «чекаю на тебе». A talk nothing waits on (the learning talk is one
  example of many) sends no 40-minute push while its context is under 200k tokens: «навіть коли прокисне, їй не
  дуже дорого відновлювати. А спама не буде». Such a talk gets one push a day reminding it exists and is worth
  finishing. Who marks «something waits» at start: the Lead. This is the lowest level of
  urgency, settled; the owner talks level by level («Ми зараз говоримо тільки про найнижчий рівень критичності»).
  A talk nothing waits on at 200k or more is the next level, open.
- 2026-12-11, lowest level refined (owner answers to three points):
  1. Default: a talk is quiet (lowest level); the Lead marks only a talk something waits on. Owner: «так».
  2. The daily reminder comes about one day after the talk's last activity, give or take, not at a fixed hour, so
     pushes of several talks come spread out: «щоб воно розкидано кидало ці пуші, а не в один момент, щоб я їх
     зранку згорнув і забувся про них». Repeats daily.
  3. After 3 days with no answer it keeps pushing daily: «хай мене задовбує», until he closes the talk or says
     plainly he wants no pushes for it (that phrase turns the reminder off for that talk).
  4. Night: a reminder that would fall between 23:00 and 08:00 is moved earlier, to the evening before the night
     (about 22:00, spread a little), not to the morning. Owner: «якщо з твого прикладу 23:30, то нагадування треба
     скедюлити на нехай там 10:00 вечора».
- 2026-12-11, level 2 (nothing waits, context 200k or more): owner first «так» to one 40-minute push, then in the same
  message: «Можна писати рекомендацію, щоб скомпактити сесію, якщо вона більше 200 тисяч. І тоді вже після скомпакту
  не буде сенсу ... силати ці пуші. Тобто слати тільки раз в день.» Checked fact: the watcher's move ask already
  gives a «Discuss:»/«Interaction:» session a «кастомний компакт» after 50 minutes of silence when it grew 50k since
  its last move (plugins/dev-kit/skills/project-lead/SKILL.md, «Move ask»; claude-facts.md, cache lives about one
  hour). So a big quiet talk is compacted automatically while its cache is warm. Proposed to the owner: quiet talks of
  any size get no 40-minute push, only the daily reminder. Waiting for his answer.
- 2026-12-11, level 2 settled (owner «так»): quiet talks of any size get no 40-minute push, only the daily reminder;
  the 200k threshold is dropped. Owner asked whether a never-compacted talk is ever compacted: yes, checked in
  plugins/pc-kit/scripts/watch-servers.ps1 (MoveBase is the size first seen idle after start or last move;
  Test-MoveGrown), so the move ask covers it. Levels 1 and 2 are one level now: «тиха розмова».
- 2026-12-11, level 3 settled (owner «так»): a talk another session waits on (it stands until the talk's decision)
  pushes once after 40 minutes of silence, then the daily reminder (same timing and night rule as the quiet talk).
  «A build starts after the talk» does not count: nearly every talk ends so, and nothing stands meanwhile.
  Owner's addition: the Lead marks the talk critical when someone needs its result to go on: another session, another
  project's Lead and so on («ліду потрібно там комусь віддати результат роботи цієї сесії, щоб хтось інший продовжив
  роботу»). Same as point 1 of the lowest level (default quiet, the Lead marks only these), with the waiting party
  widened to other projects.
- 2026-12-11 (owner «так»): the Lead may mark a talk critical, or take the mark off, at any point of the talk, not
  only at start; the session's pushes follow the current mark.
- 2026-12-11, Manager sessions and a 5-hour step for all (owner): «Давай через 40 хвилин воно кидає. Відповідно, якщо
  активності не було, то нехай кидає ще через 5 годин. Або на наступний ранок. І після цього, якщо проігноровано, то
  вже по стандартну через день.» Then: «Давай для всіх це 5-годинний додамо.», «Я ж сказав для всіх».
  Result, every session that waits on the owner:
  - Manager waiting on the owner (the Lead's reminder): first push after 40 minutes (was 20), then 5 hours after,
    then daily (replaces the 10-hour repeat only for urgent items).
  - Critical talk: 40 minutes, then 5 hours, then daily.
  - Quiet talk: no 40-minute push; 5 hours after the last activity, then daily.
  - A 5-hour push that would fall at night (23:00-08:00) moves to the next morning (owner: «Або на наступний ранок»);
    the daily one moves earlier, to about 22:00 (earlier point 4).
- 2026-12-11: a Manager never pushes itself; the Lead pushes for its wait and is responsible («То має лід слать, пуш, і
  він відповідальний. А менеджер – це просто робітник»). The push text keeps naming the waiting session («Та нехай
  якраз лід вказує, що за сесія там чекає. Це непогана практика»).
- 2026-12-11, critical items (owner «Так, на кожну проблему свій пуш від ліда»): every critical item (a crashed
  session, an urgent question, a risk to data or money) gets its own Lead push, even while the owner has not answered
  the earlier one; the «only when the queue goes from no question to one» limit goes. Owner: pushes stack per sending
  session on the phone («Для кожної сесії окремо ... вони стакаються»), so this is not spam.
- 2026-12-11 (owner «Так»): the watcher's pushes (size push at 70% of a window; fallback when a Lead is not reachable)
  and the projects' own push kinds stay as they are.

## Owner's approval

Owner's «так» (2026-12-11) to the short plan «Коли слати пуші» (5 points: quiet talk 5 h then daily; critical talk and
Manager 40 min, 5 h, daily; night shift; every critical item its own Lead push; one push format and «Надіслано пуш
(час)»). The points below are what the builders build.

1. Talk kinds. A «Discuss:» or «Interaction:» session is quiet by default. The Lead marks it critical when another
   session or another project's Lead stands until its result; the Lead may set or take off the mark at any point of
   the talk, and the session's pushes follow the current mark. «A build starts after the talk» does not make it
   critical.
2. Quiet talk: no 40-minute push, whatever its context size (the watcher's move ask already gives a big quiet talk a
   «кастомний компакт» after 50 minutes of silence while its cache is warm). It pushes 5 hours after its last
   activity, then about every 24 hours counted from its last activity (give or take, so several talks spread out, not
   one fixed hour): «через день від останньої активності, або там плюс-мінус». It keeps pushing daily
   until the owner closes the talk or says plainly he wants no pushes for it; that phrase turns its reminders off.
   The reminder says the talk exists and is worth finishing.
3. Critical talk: one push after 40 minutes of silence, then 5 hours after, then daily, same as point 2 otherwise.
4. Manager (a work session) waiting on the owner: never pushes itself; the Lead pushes for it after 40 minutes (was
   20), then 5 hours after, then daily, for every Manager wait, urgent or not (replaces the 10-hour repeat that
   was only for urgent items; owner: «Я ж сказав для всіх»). The push names the waiting session.
5. Night 23:00-08:00, for every waiting session of points 2-4: a 40-minute or 5-hour push that would fall at night
   moves to the next morning (owner: «через 5 годин. Або на наступний ранок»); a daily one moves earlier, to about
   22:00 of the evening before. Critical items (point 6) push at any hour, as today.
6. Critical items (a crashed session, an urgent question, a risk to data or money): every one gets its own Lead push,
   even while the owner has not answered earlier ones; the «only when the queue goes from no question to one» limit
   goes. Phone pushes stack per sending session, so this is not spam.
7. Unchanged: the watcher's pushes (size push at 70% of a window; fallback when a Lead cannot be reached), projects'
   own push kinds with no shared cap, the shared minimum push format in base-rules.md.
8. Deferred idea (IDEAS.md): a project's own session kind picks its push level.
9. The chat line of a push turn: in place of «Без змін» the session writes «Надіслано пуш (<HH:MM>)» with the push's
   time (owner: «Замість цього краще писати надіслано пуш (час)», dictated as «наіслант пуш»). When the tool answers «Not sent ...»
   (it did not send, e.g. the owner is active at the computer), the session writes the default «Без змін.» unchanged,
   so it does not catch the eye (owner: «нехай, мабуть, пише просто дефолтове без змін, щоб воно мені не кидалось в
   очі», then «Так, тобто взагалі не редагувати дефолтову заглушку»; replaces an earlier «Чекаю на тебе (<HH:MM>)»). «Not sent» is not an error; a failed
   call still goes to the Lead as a ПУШ message. This replaces the 2026-12-08 «Без змін
   after a push stays» rule (docs/features/fewer-pushes.md).
10. One push format for every push (owner: «нехай буде якийсь один конкретний формат ... щоб вони дуже не
    відрізнялися один від одного, щоб це легко читалось»). Body (the phone titles each push with the sender's name):
    «<who> <what> <how long> · <what is needed>», the part after « · » only when something is needed.
    - A session about itself (no subject): `чекаю 5 год`, `чекаю 4 дні · закінчи або вимкни пуші`,
      `чекаю 40 хв · на мене чекає L: Job`.
    - The Lead about another session: the session name in «» and « - » after it (owner: «назва сесії, потім без
      якихось роздільників повідомлення. Це буде розмиватися», then «Okay» to this form):
      `«M: Каталог» - чекає 5 год`, `«M: Каталог» - чекає 10 хв · питання: видаляти старі записи?`,
      `«M: Кошик» - впала 2 хв тому`, `«M: Оплата» - зупинилась 5 хв тому · ризик: міграція зітре замовлення`.
    - No «відкрий Lead» tail anywhere: tapping the push opens the sending session (owner: «натиснувши на цей пуш, лід
      якраз і відкриється»; his own observation, not in claude-facts.md).
    - Projects' own push kinds and the watcher's pushes keep their own texts (point 7).
