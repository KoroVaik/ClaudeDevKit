# Push text: no session name in the body

Status: started 2026-12-10 by L: ClaudeDevKit, from the owner's request passed by «Discuss: Сповіщення про співбесіди» (Job).

Owner's words: «Також подивись скріншот, на ньому видно, що пуші шлються із дублюючим тайтлом і тілом тексту. Передай цю інформацію DevKit-ліду, нехай краще організує ці повідомлення. Тобто тайтл – це назва сесії, а тіло – це те, що в повідомленні.»

Seen: a reminder push shows title «Discuss: Сповіщення про співбесіди», then «Claude», then body «Discuss: Сповіщення про співбесіди: чекаю на тебе». The phone already titles each push with the session name.

Task: every push text the plugins make a session send drops the leading session name (and «L: <project>:»), keeping only the message: the self-push of Discuss and Interaction sessions (plugins/dev-kit/scripts/self_push.py, project-lead SKILL.md), the Lead's critical, reminder and ПУШ pushes (project-lead SKILL.md, «Owner queue and critical items»), PC Service pushes (plugins/pc-kit/rules/hub.md) and any other place a grep finds. Keep pushes readable alone: where a push names another session (the Lead's reminder about «M: X»), that other name stays. Test pushes keep «Тест N · HH:MM».

Success criterion: a grep shows no push template starting with its own session name; tests of self_push pass; release routine.

Done 2026-12-10: self-push sends `чекаю на тебе`; Lead critical/reminder/ПУШ pushes and PC Service pushes drop their own session name (other sessions' names stay); fewer-pushes feature doc updated; dev-kit 0.1.220 (clean), pc-kit 0.1.65. Watcher texts already name only other sessions, unchanged.
Spend: ~1% of the weekly limit, estimate; API: 0 USD
