"""A background session that stands on a permission prompt of Claude Code (docs/features/fewer-pushes.md): the
event for the Lead, the push text and the talk's own push (the mark is in test_title_count.py, the push in
test_watch_servers_held.py). The entries have the fields of a live probe with claude 2.1.358, 2026-12-31."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins" / "dev-kit" / "scripts"))
import dev_kit_state  # noqa: E402
import held_prompt  # noqa: E402
import self_push  # noqa: E402
import sessions  # noqa: E402

SID = "aaaa1111-0000-0000-0000-000000000001"
NAME = "Discuss: Меню"
NEEDS = "approve Bash: cat > x.mjs | rm C:/x/a.mjs"


class HeldPromptTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        env = mock.patch.dict(os.environ, {
            "DEV_KIT_STATE_DIR": str(self.tmp / "state"), "DEV_KIT_JOBS_DIR": str(self.tmp / "jobs"),
            "DEV_KIT_PROJECTS_DIR": str(self.tmp / "projects"), "DEV_KIT_NIGHT_HOURS": "0-0",
            sessions.AGENTS_ENV: str(self.tmp / "agents.json")})
        env.start()
        self.addCleanup(env.stop)
        self.project = self.tmp / "project"
        self.project.mkdir()
        self.registry = Path(dev_kit_state.project_state_dir(str(self.project)))
        self.registry.mkdir(parents=True, exist_ok=True)
        (self.registry / "sessions.json").write_text(json.dumps(
            [{"id": SID, "name": NAME, "worktree": str(self.project), "task": "t", "status": "active"}]), encoding="utf-8")

    def stand(self, minutes, **agent):
        """The session has stood on a prompt for `minutes`; None: it works again."""
        held = {} if minutes is None else {"waitingFor": "permission prompt"}
        status = "busy" if minutes is None else "waiting"
        self.start = int(time.time() - (minutes or 0) * 60)
        entry = {"id": SID[:8], "sessionId": SID, "pid": os.getpid(), "kind": "background", "name": "(1!) " + NAME, "state": "blocked",
                 "status": status, **held, **agent}
        (self.tmp / "agents.json").write_text(json.dumps([entry]), encoding="utf-8")
        for path, data in ((self.tmp / "sessions" / f"{os.getpid()}.json", {
                "pid": os.getpid(), "jobId": SID[:8], "sessionId": SID, "status": status, "statusUpdatedAt": self.start * 1000, **held}),
                (self.tmp / "jobs" / SID[:8] / "state.json", {"sessionId": SID, "needs": NEEDS, "tempo": "blocked"})):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data), encoding="utf-8")

    def run_main(self, *words):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = sessions.main(["--project", str(self.project), *words])
        self.assertEqual(0, code)
        return out.getvalue().splitlines()

    # protects: Rule
    def test_the_lead_hears_once_of_each_prompt_and_not_in_its_first_minutes(self):
        self.stand(2)  # one of the session's own turn ends by itself after 2 minutes
        self.assertEqual([], self.run_main("check"))
        self.stand(5)
        line = f"held | {NAME} | {SID} | 5 min, approve Bash: cat > x.mjs / rm C:/x/a.mjs | {self.start}"
        self.assertEqual([line], self.run_main("check"))
        self.run_main("mark", "--kind", "held", "--id", SID, "--key", str(self.start))
        self.assertEqual([], self.run_main("check"))
        self.stand(4)  # the next prompt
        self.assertEqual(1, len(self.run_main("check")))
        self.stand(None)
        self.assertEqual([], self.run_main("check"))

    # protects: Contract - the watcher reads these lines
    def test_held_gives_the_push_of_background_sessions_only(self):
        self.stand(5)
        self.assertEqual([f"held-{SID[:8]}-{self.start} | Чекає на тебе: «{NAME}» - дозволь або відхили команду (5 хв)"], self.run_main("held"))
        self.stand(500, name="M: " + "довга назва " * 20)
        text = self.run_main("held")[0].split(" | ")[1]
        self.assertLess(len(text), 200)
        self.assertTrue(text.endswith("(8 год)"), text)
        self.stand(5, id=None)  # the owner's own session: he sees the prompt there
        self.assertEqual([], self.run_main("held"))
        self.stand(5, waitingFor="input")
        self.assertEqual([], self.run_main("held"))

    # protects: Bug - a talk whose helper stood on a prompt asked the owner for an answer nobody waited for
    def test_a_talk_sends_no_push_of_its_own_while_it_stands_on_a_prompt(self):
        self.stand(5)
        self.assertEqual((True, False), (held_prompt.stands(SID, time.time()), held_prompt.stands("other", time.time())))
        folder, sent, slept = self_push.root(), [], []
        since = time.time() - 6 * 3600
        self_push.save(folder, SID, {"name": NAME, "since": since, "sent": 0})

        def sleep(_seconds):
            slept.append(self_push.load(folder, SID)["sent"])
            self.stand(None)

        def sender(_name, text, _folder):
            sent.append(text)
            self_push.clear(folder, SID)
            return True
        self_push.wait(folder, SID, sleep=sleep, sender=sender)
        self.assertEqual(([0], 1), (slept, len(sent)))


if __name__ == "__main__":
    unittest.main()
