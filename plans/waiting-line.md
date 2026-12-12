# «Чекаю на твою відповідь» in place of «Без змін» while a question is open

Status: started 2026-12-13 by the Lead on the owner's «Так.» in the Lead chat.

Owner's words (2026-12-13, L: ClaudeDevKit):
- «Давай, коли ти пишеш без змін, а зверху було питання, на яке я маю відповісти, ти також маєш вказати, що є якесь питання до мене. Тобто, запитати, або не запитати, а вказати, чекаю відповідь на питання. Замість без змін.»
- «Давай, мабуть, краще писати. Чекаю відповідь на одне питання або на 2 питання. Тобто, якщо зараз задано там зверху 2 питання, то 2. Якщо одне, то одне. І навіть якщо там в списку 200 питань, а задано тільки 2 питання, ти все одно пишеш, що чекаєш на 2 питання відповідь.»
- Agreed form (Lead's proposal, owner «Так.»): «Чекаю на твою відповідь на N питання (з ЧЧ:ХХ).», N = the number of questions in the window the Lead showed last (1 or 2), never the queue size; the time is that message's time; with two items the line «Приймаєш мої поради до обох?» stays under it, so a bare «так» still answers the window.

Scope: dev-kit:project-lead «Forced output» (the one-dot no-change line), the `dev-kit-sessions unchanged` command (prints the new line when the last Lead message had a window, with N), the Lead reply-form Stop hook (accepts the new line, checks N and the time), docs/features/lead-messages-to-the-owner.md. With no question open «Без змін з ЧЧ:ХХ...» stays as is. Rule text edits go through rules-kit:edit-rules.

Success criterion: with one item shown, `unchanged` prints «Чекаю на твою відповідь на 1 питання (з ЧЧ:ХХ).»; with two, «... на 2 питання ...» and the hook accepts it with the closing line; with no question it prints the old line; tests cover the three cases.
