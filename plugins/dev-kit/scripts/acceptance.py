"""A script accepts a Manager's finished work (docs/features/hand-work-to-the-project-lead.md, "A script merges the plain
cases"): it does the steps of the Lead's skill, "Acceptance and merge", that need no judgment, so the Lead gets one letter with the result.

1. `mail send` of a `ГОТОВО`: when `reason` finds nothing against it, the letter is not put into the Lead's mailbox but
   staged in `<state folder>/mail-accept/<letter id>.json`, so the Lead cannot start the same merge.
2. `mail due` (the watcher, every round, outside every session): `due` gives back the letters that waited too long or whose run died,
   and names the one whose sender's turn is over; the caller starts `dev-kit-sessions mail accept --letter <id>` detached, one per project at a time.
   With the watcher down the Lead's `mail read` and the hook `lead-mail-inject.py` give the late ones back.
3. `mail accept`: `reason` and `went_on` are asked, then `merge`, then `went_on` again and `close`; the letter goes to the Lead with
   what was done, or with why nothing was merged.

Every case with a doubt goes to the Lead: `reason` and `merge` give it in words. A step that fails after the merge stops the
rest, and the letter names it. Nothing is forced, pushed or reset; a refused merge is aborted and leaves the branch as it was."""
import filecmp
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import message_kinds
import session_mailbox as mailbox
import session_titles
from dev_kit_state import CREATE_NO_WINDOW

STAGE = "mail-accept"
WAIT_S = 300     # a staged letter whose acceptance has not started this long goes to the Lead as it is
START_S = 120    # a started run that has not written its pid after this long never began
RUN_S = 3000     # a run is dead after this long, whatever its pid says (all its steps' limits together are shorter)
STEP_S = 240     # one closing step (the archive waits up to 90 s for the app)
DOCS_SHOWN = 12
SHARED = re.compile(r"^M: Docs\b")
# Words of a letter that ask the Lead for more than a merge, or keep the session open.
ASKS = re.compile(r"\?|частин|не закрива|не злива|не вида|решт[аиу]\b|після відповід|виріши|рішення|перед злиттям"
                  r"|\bpart\b|(?:do not|don't|not) (?:merge|close)|keep\b.{0,20}\bopen", re.IGNORECASE)
PART = re.compile(r"\A[^\n]*не закрива", re.IGNORECASE)  # «ГОТОВО - частина: <що>, сесію не закривай»: the session goes on
# What the letter needs must begin with the bare merge: a known form, so a condition in any words goes to the Lead. What comes after it is the Lead's.
NEED = re.compile(r"(?<!не )(?:Потрібно|Треба)\s*:?\s*(?:злити|злиття)(?:\s+гілку)?(?:\s+`?[\w-]+/[\w./-]*[\w-]`?)?(?:\s+[ву]\s+main)?"
                  r"(?:\s+(?:і|й|та)\s+закрити(?:\s+сесію)?)?(?:\s*\([a-z-]+ \d[^()\n]*\))?\s*(?:;|\.(?=\s|$)|,\s*(?:далі|потім)\b|\n|$)", re.IGNORECASE)
LATER = re.compile(r"\b(?:спершу|спочатку|щойно|як тільки|за умови|не раніше|дочека\w*)|сесі\w+.{0,20}відкрит|відкрит\w*.{0,20}сесі", re.IGNORECASE)
# A session that began from a handoff: what was agreed or started before it is not in its transcript.
RESUMED = re.compile(r"(?:^\s*/\S*|<command-name>/\S*)continue-work-in-another-context\b|^\s*/\S+\s+handoff:")
# Ignored files a build or a run makes again; any other ignored file is lost with the working copy, so the Lead looks.
REMADE = {"__pycache__", "node_modules", ".venv", "venv", "bin", "obj", "dist", "build", ".pytest_cache", ".agent-env", "Library",
          "Temp", "Logs"}
MAY_MESSAGE = re.compile(r"May message\s*:", re.IGNORECASE)
NOT_COUNTED = ":!.claude/worktrees"


def git(folder, *args, timeout=120):
    """(exit code, output) of a git command; a git that cannot run counts as failed."""
    try:
        done = subprocess.run(["git", "-C", str(folder), *args], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=timeout,
                              creationflags=CREATE_NO_WINDOW if os.name == "nt" else 0)
    except (OSError, subprocess.SubprocessError) as exc:
        return 1, type(exc).__name__
    return done.returncode, (done.stdout if done.returncode == 0 else done.stdout + done.stderr).strip("\n")


def lines(answer):
    return [line for line in answer[1].splitlines() if line.strip()]


def repository(project):
    """(main checkout, its trunk) or (None, why)."""
    code, out = git(project, "worktree", "list", "--porcelain")
    main = re.search(r"^worktree (.+)$", out, re.M) if code == 0 else None
    if not main:
        return None, "git не показує головну копію"
    trunk = git(main.group(1), "branch", "--show-current")[1].strip()
    if trunk not in ("main", "master"):
        return None, f"головна копія стоїть не на main, а на «{trunk or 'коміті без гілки'}»"
    return main.group(1), trunk


def talk_waits(state_dir, name):
    """Whether a talk or an «Interaction:» session wrote a letter that names this Manager: it may wait for its result."""
    for path in mailbox.mail_dir(state_dir).glob("*/**/*.json"):
        letter = mailbox._read(path)
        if (letter and session_titles.bare(letter.get("from")).startswith(session_titles.TALK_PREFIXES)
                and name in str(letter.get("text"))):
            return True
    return False


def prompts(transcript):
    """(epoch, text, from another session) of each message that started a turn or came into one, the first prompt first;
    host notes and tool results are left out. One taken in the middle of a turn is an `attachment` row (claude-facts.md, "A message
    to a busy session is absorbed into its running turn at the next tool-result boundary")."""
    with open(transcript, encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            if '"user"' not in raw and '"queued_command"' not in raw:
                continue
            try:
                entry = json.loads(raw)
            except ValueError:
                continue
            item = entry.get("attachment") or {}
            if entry.get("type") == "attachment" and item.get("type") == "queued_command" and not entry.get("isSidechain"):
                kind = (item.get("origin") or entry.get("origin") or {}).get("kind")
                text = "\n".join(message_kinds._texts(item.get("prompt")))
                if kind in ("peer", "human") and text.strip():
                    yield mailbox.epoch(entry.get("timestamp")), text, kind == "peer"
                continue
            peer = (entry.get("origin") or {}).get("kind") == "peer"
            if entry.get("type") != "user" or entry.get("isSidechain") or (entry.get("isMeta") and not peer):
                continue
            text = "\n".join(message_kinds._texts((entry.get("message") or {}).get("content")))
            if text.strip():
                yield mailbox.epoch(entry.get("timestamp")), text, peer


def talk_part(transcript, at):
    """Why the transcript says that the owner or a talk takes part in this work, or ''. The first prompt is the Lead's, though
    the transcript shows it as the owner's; a «May message: ...» line in it or in a session's message names a talk."""
    seen = list(prompts(transcript))
    if any(RESUMED.search(text) for _, text, _ in seen):
        return "сесія почалась із перенесеного контексту, її початку скрипт не бачить"
    if any(MAY_MESSAGE.search(text) for number, (_, text, peer) in enumerate(seen) if peer or not number):
        return "на цю роботу чекає розмова з власником"
    wrote = mailbox.owner_last(transcript)[0]
    if wrote is not None and seen and wrote != seen[0][0] and at - wrote < mailbox.TALK_OWNER_MINUTES * 60:
        return "власник щойно писав у цій сесії"
    return ""


def went_on(state_dir, letter, transcript, busy):
    """Why the session has work newer than its `ГОТОВО`, or ''. `busy()`: a turn of it runs now."""
    if busy():
        return "сесія знову працює"
    if mailbox.folders(state_dir).get(letter.get("from_id")):
        return "у сесії є непрочитані листи"
    sent = mailbox.epoch(letter.get("sent")) or 0  # whole seconds
    if any(at is not None and at > sent + 1 for at, _, _ in prompts(transcript)):
        return "після листа сесія отримала нове повідомлення"
    return ""


def simply_merge(text):
    """Whether the letter needs a merge now, with no condition before it."""
    need = NEED.search(text)
    return bool(need) and not (ASKS.search(text) or LATER.search(text[need.start():]))


def lost_files(main, worktree):
    """The ignored files that would go with the working copy: no build makes them again and main holds no equal copy."""
    def kept(path):
        try:
            return filecmp.cmp(os.path.join(worktree, path), os.path.join(main, path), shallow=False)
        except OSError:  # a folder, or no such file in main
            return False

    linked = {path.replace("\\", "/") for path in links(main)
              if os.path.isjunction(os.path.join(worktree, path)) or os.path.islink(os.path.join(worktree, path))}
    answer = git(worktree, "status", "--porcelain", "--ignored")
    if answer[0]:
        return ["git їх не показує"]
    ignored = [line[3:].strip('"').rstrip("/") for line in lines(answer) if line.startswith("!!")]
    return [path for path in ignored if path not in linked and not REMADE & set(path.split("/")) and not path.endswith(".pyc")
            and not kept(path)]


def branch_reason(main, trunk, worktree):
    """Why the Lead must look at the branch itself, or ''."""
    if git(main, "status", "--porcelain", "--", ".", NOT_COUNTED) != (0, ""):
        return "у головній копії є незбережені зміни"
    if os.path.normcase(os.path.realpath(main)) == os.path.normcase(os.path.realpath(worktree)):
        return "робота йшла в головній копії"
    branch = git(worktree, "branch", "--show-current")[1].strip()
    if not branch or branch == trunk:
        return "робоча копія не на своїй гілці"
    if git(worktree, "status", "--porcelain") != (0, ""):
        return "у робочій копії є незакомічені або нові файли"
    lost = lost_files(main, worktree)
    if lost:
        return f"разом із копією зникнуть файли поза git: {', '.join(lost[:3])}"
    if git(main, "merge-base", "--is-ancestor", branch, trunk)[0] == 0:
        return f"у гілці {branch} немає нових комітів"
    changed = git(main, "diff", "--name-status", "-M", f"{trunk}...{branch}")
    if changed[0] or any(line[0] in "DR" for line in lines(changed)):
        return "гілка видаляє або перейменовує файли"
    ours = git(main, "diff", "--name-only", f"{trunk}...{branch}")
    theirs = git(main, "diff", "--name-only", f"{branch}...{trunk}")
    if ours[0] or theirs[0]:
        return "git не порівнює гілку з main"
    both = set(lines(ours)) & set(lines(theirs))
    if both:
        return f"нові коміти main змінюють ті самі файли: {', '.join(sorted(both)[:3])}"
    return ""


def reason(state_dir, project, letter, record, transcript, at):
    """Why this finished work goes to the Lead as before, or ''."""
    if not record or record.get("status") != "active" or record.get("owner"):
        return "сесії немає серед активних"
    name = str(record.get("name") or "")
    if not name.startswith(session_titles.MANAGER_PREFIXES) or SHARED.match(name):
        return "це не звичайна робоча сесія"
    if not record.get("worktree") or not Path(record["worktree"]).is_dir() or not transcript:
        return "немає робочої копії або запису розмови"
    if record.get("predecessor"):
        return "сесія продовжує іншу, її початку скрипт не бачить"
    if not simply_merge(letter["text"]):
        return "лист просить більше, ніж злити"
    try:
        why = talk_part(transcript, at)
        if why or talk_waits(state_dir, name):
            return why or "на цю роботу чекає розмова з власником"
        with open(transcript, encoding="utf-8", errors="replace") as handle:
            if message_kinds.own_runs(handle):
                return "у сесії ще йде її власний запуск"
    except OSError:
        return "запис розмови не читається"
    main, trunk = repository(project)
    return branch_reason(main, trunk, record["worktree"]) if main else trunk


# --- The staged letters -----------------------------------------------------------------------------------------------

def stage(state_dir, letter):
    mailbox._write(Path(state_dir) / STAGE / f"{letter['id']}.json", letter)


def staged(state_dir):
    return [letter for letter in map(mailbox._read, sorted((Path(state_dir) / STAGE).glob("*.json"))) if letter]


def delivered(state_dir, letter):
    """Whether the letter is in a mailbox already, waiting or read."""
    return any(mailbox.mail_dir(state_dir).glob(f"*/**/{letter['id']}.json"))


def unstage(state_dir, letter):
    """Take the letter off the stage; a file another process holds open now is taken off in a later round."""
    try:
        (Path(state_dir) / STAGE / f"{letter['id']}.json").unlink(missing_ok=True)
    except OSError:
        pass


def give(state_dir, letter, note):
    """Put a staged letter into its receiver's mailbox with the script's words after it; nothing when another process gave it."""
    if delivered(state_dir, letter) or not (Path(state_dir) / STAGE / f"{letter['id']}.json").exists():
        return
    letter = {key: value for key, value in letter.items() if key not in ("started", "pid")}
    letter["text"] = f"{letter['text']}\n{note}"
    mailbox.store(state_dir, letter)
    unstage(state_dir, letter)


def due(state_dir, at, idle, alive, starts=True):
    """Give back the letters that waited too long; the letter whose acceptance starts now, else None. `idle(sender id)`: its
    turn is over; `alive(pid)`: the process runs. One run at a time: the next one starts when the first has given its letter, and
    a letter queued behind it waits WAIT_S as any other. `starts` False (the owner's stop): nothing starts and no letter waits."""
    waiting, running = [], False
    for letter in staged(state_dir):
        if delivered(state_dir, letter):
            unstage(state_dir, letter)
            continue
        if not letter.get("started"):
            waiting.append(letter)
            continue
        lasts = at - letter["started"]
        if lasts >= RUN_S or (not alive(letter["pid"]) if letter.get("pid") else lasts >= START_S):
            give(state_dir, letter, "Скрипт почав приймати роботу й не закінчив: перевір, що вже злито, і доведи до кінця за «Acceptance and merge».")
        else:
            running = True
    ready = next((letter for letter in waiting if idle(letter.get("from_id"))), None) if starts and not running else None
    for letter in waiting:
        if letter is ready:
            continue
        if not starts:
            give(state_dir, letter, not_merged("автоматику вимкнено"))
        elif at - (mailbox.epoch(letter.get("sent")) or 0) >= WAIT_S:
            give(state_dir, letter, not_merged("не зміг почати за 5 хвилин"))
    if ready is None or not (Path(state_dir) / STAGE / f"{ready['id']}.json").exists():  # the Lead's read took it meanwhile
        return None
    stage(state_dir, {**ready, "started": at})
    return ready


def give_late(state_dir, at, alive):
    """The Lead looks at its mailbox itself: what the watcher did not start in time comes with it."""
    try:
        due(state_dir, at, lambda sender: False, alive)
    except Exception:  # it must not hide the letters that wait in the mailbox; the watcher's next round tries again
        pass


# --- The work ---------------------------------------------------------------------------------------------------------

def not_merged(why):
    return f"Скрипт не злив: {why}. Прийми як завжди («Acceptance and merge»)."


def merge(main, trunk, worktree):
    """(branch, its changed docs) after the merge into the trunk, or (None, why) with nothing changed on the trunk."""
    branch = git(worktree, "branch", "--show-current")[1].strip()
    docs = [path for path in lines(git(main, "diff", "--name-only", f"{trunk}...{branch}")) if path.endswith(".md")]
    if git(main, "merge-base", "--is-ancestor", trunk, branch)[0] != 0:  # main moved, with no file in common
        if git(worktree, "merge", "--no-edit", trunk)[0] != 0:
            git(worktree, "merge", "--abort")
            return None, f"конфлікт із {trunk}"
    code, said = git(main, "merge", "--ff-only", branch)
    return (branch, docs) if code == 0 else (None, f"git відмовив: {' '.join(said.split())[:200]}")


def run(argv, cwd):
    """(exit code, output on one line) of a closing step."""
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_CODE_SESSION_ID"}
    try:
        done = subprocess.run(argv, cwd=str(cwd), stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=STEP_S, env=env, creationflags=CREATE_NO_WINDOW if os.name == "nt" else 0)
    except (OSError, subprocess.SubprocessError) as exc:
        return 1, type(exc).__name__
    return done.returncode, " ".join((done.stdout + done.stderr).split())[:300]


def links(main):
    """The paths of the `link` rows of the profile's `| Path | How |` table (section `## project-lead`)."""
    try:
        text = (Path(main) / ".claude" / "dev-kit.md").read_text(encoding="utf-8-sig")
    except OSError:
        return []
    return [path.rstrip("/\\") for path in re.findall(r"^\|\s*`?([^`|]+?)`?\s*\|\s*`?link`?\s*\|\s*$", text, re.M)]


def unlink(main, worktree):
    """Remove the junctions the Lead made (the link itself, never its target); (0, '') or (1, why)."""
    for path in links(main):
        link = os.path.join(worktree, path)
        try:
            if os.path.isjunction(link):
                os.rmdir(link)
            elif os.path.islink(link):
                os.unlink(link)
        except OSError as exc:
            return 1, f"{path}: {type(exc).__name__}"
    return 0, ""


def close(main, record, branch, short, claude, newer):
    """Close the session and clean up, step by step in the order of the Lead's skill; '' or the words on the failed step. `newer()`:
    why the session has newer work, asked again right before it is removed."""
    scripts = Path(__file__).resolve().parent
    python = [sys.executable, "-X", "utf8"]
    book = [*python, str(scripts / "sessions.py"), "--project", str(main)]
    worktree = record["worktree"]

    def remove():
        why = newer()
        code, said = (1, why) if why else run([claude, "rm", short], main)
        return code or "removed" not in said, said

    steps = (
        ("end", lambda: run([*book, "end", "--id", record["id"], "--outcome", "accepted"], main)),
        ("dev-kit-app stop", lambda: run([*python, str(scripts / "run_app.py"), "stop", "--project", worktree], main)),
        ("claude rm", remove),
        ("archive", lambda: run([*book, "archive", "--id", record["id"]], main)),
        ("прибрати link", lambda: unlink(main, worktree)),
        ("dev-kit-worktree remove", lambda: run([*python, str(scripts / "remove_worktree.py"), "remove", worktree], main)),
        ("git branch -d", lambda: git(main, "branch", "-d", branch)),
    )
    kept = []
    for name, step in steps:
        code, said = step()
        if not code:
            continue
        kept.append(f"«{name}» не вдалось ({said or f'код {code}'})")
        if name not in ("archive", "dev-kit-app stop"):  # nothing after these two depends on them
            kept.append("далі не йшов, доведи до кінця за «Acceptance and merge»")
            break
    return "; ".join(kept)


def accept(state_dir, project, letter, record, transcript, short, claude, at, busy):
    """Accept one staged letter and give it to the Lead; what was written after it."""
    why = (reason(state_dir, project, letter, record, transcript, at) or went_on(state_dir, letter, transcript, busy)
           or ("" if short and claude else "сесію немає як закрити"))
    if not why:
        main, trunk = repository(project)
        branch, docs = merge(main, trunk, record["worktree"])
        why = "" if branch else docs
    if why:
        note = not_merged(why)
    else:
        def newer():
            return went_on(state_dir, letter, transcript, busy)

        why = newer()
        failed = (f"сесію не закрито, бо {why}: подивись, чи все злито, і закрий її за «Acceptance and merge»" if why
                  else close(main, record, branch, short, claude, newer))
        more = f" і ще {len(docs) - DOCS_SHOWN}" if len(docs) > DOCS_SHOWN else ""
        note = (f"Скрипт злив {branch} у {trunk}, не запушено. " + (f"Але: {failed}. " if failed else "Сесію закрито, гілку й копію прибрано. ")
                + (f"Змінені документи: {', '.join(docs[:DOCS_SHOWN])}{more}. " if docs else "Документів не змінено. ")
                + "Лишилось тобі: глянути цей перелік, решта «Потрібно» з листа, пуш за правилами, рядок власнику, наступна робота.")
    give(state_dir, letter, note)
    return note
