# Discuss: English labels in replies

Owner, 2026-12-13, in L: ClaudeDevKit, to the Lead's question «Зробити так, щоб написи в англійських відповідях (поради,
кнопки) були однакові щоразу? (зараз їх щоразу придумують заново)»: «Запусти обговорення щодо цих надписів.»

Background (rules-checker, 2026-12-13): the owner's global `C:/Users/korov/.claude/CLAUDE.md`, «Reply language», says an
English reply uses agent-kit's English forms ("Recommend: yes - <reason>", "Done" / "Didn't work", "helper: <type> ·
model: ...", "Waiting for confirmation"). Those forms are in agent-kit's `values.json`, but
`C:/Users/korov/.claude/agent-kit.json` overrides `labels.advice`, `labels.buttons`, `templates.launch` and
`templates.request_fallback` with Ukrainian ones, so after the merge no English forms remain and an agent makes them up.

Goal of the talk: agree with the owner how the labels of English replies should look and where they live.

## Owner's approval

(written by the talk session)
