"""A session for work by hand is titled `Do: <what>`; the old `Interaction: <what>` of a live session or a past record counts
the same, with or without the marks before an app title, in every plugin that matches titles (session_titles.py)."""
import importlib.util
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

PLUGINS = Path(__file__).resolve().parent.parent.parent / "plugins"
POWERSHELL = shutil.which("powershell.exe") or shutil.which("powershell")
MARKS = ("", "(2) ", "(1!) ", "(3!>) ", "(>) ", "(Z) ", "(?) ", "(!?) ", "(M) ", "(Z) (2) ")
TITLES = [f"{mark}{prefix} Тест" for mark in MARKS for prefix in ("Do:", "Interaction:")]
OTHERS = ("Docs: repo", "Dodo: x", "Do it", "(x) Do: x", "Тест")  # none is a session for work by hand


def load(plugin, script):
    """A script of a plugin under a name of its own: dev-kit and rules-kit both have a `session_titles.py`."""
    folder = PLUGINS / plugin / "scripts"
    before, own = set(sys.modules), {path.stem for path in folder.glob("*.py")}
    kept = {name: sys.modules.pop(name) for name in own & before}
    sys.path.insert(0, str(folder))
    try:
        spec = importlib.util.spec_from_file_location(f"do_prefix_{plugin}_{script}".replace("-", "_"), folder / f"{script}.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(str(folder))
        for name in own & set(sys.modules):
            del sys.modules[name]
        sys.modules.update(kept)


class DoPrefixTest(unittest.TestCase):
    def check(self, match):
        self.assertEqual([], [title for title in TITLES if not match(title)])
        self.assertEqual([], [title for title in OTHERS if match(title)])

    # protects: Rule
    def test_dev_kit(self):
        push, state, titles = (load("dev-kit", name) for name in ("self_push", "talk_state", "session_titles"))
        self.assertEqual("Do:", titles.INTERACTION)
        self.check(lambda title: titles.bare(title).startswith(titles.INTERACTION_PREFIXES))
        self.check(lambda title: push.session_titles.bare(title).startswith(push.session_titles.TALK_PREFIXES))
        self.check(lambda title: state.title_count.bare(title).startswith(state.session_titles.TALK_PREFIXES))

    # protects: Rule
    def test_rules_kit(self):
        retro = load("rules-kit", "retro")
        self.check(lambda title: retro.talk_kind(title) == "Do:")
        others = [title for title in OTHERS if retro.talk.started_by_session(title)]
        self.assertEqual(([], True), (others, all(map(retro.talk.started_by_session, TITLES))))

    # protects: Rule
    def test_spend_kit(self):
        signals = load("spend-kit", "signals")
        self.check(signals.started_by_task)
        mark = load("dev-kit", "session_titles").MARK_RE.pattern
        self.assertEqual(f"^(?:{mark[1:]})+", signals.TITLE_MARKS.pattern)

    # protects: Rule
    def test_pc_kit(self):
        memory = load("pc-kit", "pc_memory")
        self.check(lambda title: memory.rank_of(title) == memory.RANK_OWNER)

    # protects: Rule
    @unittest.skipUnless(POWERSHELL, "Windows PowerShell needed")
    def test_pc_kit_watcher(self):
        lib = PLUGINS / "pc-kit" / "scripts" / "autostart-lib.ps1"
        names = [title.replace("Тест", "x") for title in (*TITLES, *OTHERS)]
        listed = ", ".join(f"'{name}'" for name in names)
        out = subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
                              f". '{lib}'; foreach ($n in @({listed})) {{ $n -cmatch $TalkNamePattern }}"],
                             capture_output=True, text=True, timeout=60)
        self.assertEqual(["True"] * len(TITLES) + ["False"] * len(OTHERS), out.stdout.split(), out.stderr)


if __name__ == "__main__":
    unittest.main()
