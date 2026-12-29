"""Which background commands only stand (plugins/dev-kit/scripts/standing_runs.py)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins" / "dev-kit" / "scripts"))
import standing_runs  # noqa: E402


class StandsTests(unittest.TestCase):
    # protects: Rule
    def test_servers_and_waits_for_the_owner_stand(self):
        for command, about in (
                ("node learning-game/server.mjs", ""), ("node learning-game/watch.mjs", "Wait until he presses Done"),
                ("cd /c/x && timeout 5400 npm run dev --prefix frontend > \"/c/a b/vite.log\" 2>&1", ""),
                ("PORT=5390 npx vite --port 5175 --strictPort", ""), ("python -I -m http.server 8765", ""),
                ("cd api; .venv/Scripts/python -m uvicorn app:app --reload", ""), ("npm start", ""),
                ("Set-Location C:\\x; npm run dev", ""), ("npm run dev | tee dev.log", ""),
                ("./tools/app --port 80", "Start the app's dev server"), ("./app", "Serve the mockups"),
                ("npm run dev:web", "Start the app for the visual check"), ("node dev-server.js", ""),
                ("flask --app x run", ""), ("node wait.mjs", "Wait for the owner to press Done"),
                ("claude remote-control --name \"MyPC server\"", "Start the MyPC server"),
                ("until [ -f done ]; do sleep 5; done", "Wait for the owner's answer in the form")):
            self.assertTrue(standing_runs.stands(command, about), (command, about))

    # Bug: a wait for the owner's press whose description did not name him kept `>` in the title
    def test_a_wait_for_a_press_that_names_nobody_stands(self):
        for about in ('Wait for the next "Done" in the game', "Wait for Done in the game", "Wait for the «Done» button",
                      "Wait for the next press of Done", "Wait for a tap on the phone", "Wait for a click in the mockup",
                      "Wait for the next answer in the form", "Watch for the next choice on the page",
                      "Wait until Done is pressed", "Wait until the button is clicked in the game"):
            self.assertTrue(standing_runs.stands("node learning-game/watch.mjs", about), about)
        for about in ('Wait for "Done" in the log', "Wait for the next Done in the build output", "Wait for the build",
                      "Wait for the Lead's answer", "Wait for the answer of the server", "Wait for the tests to be done",
                      "Wait for the CI run", "Wait until API and Vite answer", "Wait for the session's answer in the chat",
                      "Wait for the next answer in the mailbox", "Wait for the page", "Wait for the app to answer",
                      "Wait for the crawler's click on the page", "Wait until the script is done in the app",
                      "Wait for the click test in the game", "Wait for the answer in the app log",
                      'Wait for "Done" in the game log', "Wait for the next answer from the API on the page",
                      "Wait for the press release", 'Wait for "Done" in the log window',
                      "Wait for Done in the terminal window", "Wait for ready in the app", "Wait for start on the page", "Wait for a tap on the phone in the emulator run"):
            self.assertFalse(standing_runs.stands("node x/watch.mjs", about), about)

    # protects: Rule
    def test_work_and_doubt_do_not_stand(self):
        for command, about in (
                ("npm test", "Run the tests"), ("npm run build", ""), ("vite build", ""), ("npx vite build", ""),
                ("npm run dev & npm test", "Start the dev server"), ("npm run dev && npm run import", ""),
                ("npm run dev & .venv/Scripts/python crawl.py", ""), ("npm run dev & echo $(python crawl.py)", ""),
                ("python tests/test_server.py", ""), ("node scripts/build-server.js", ""),
                ("python migrate_server.py", ""), ("npm start", "Run the import"), ("npm run dev:seed", ""),
                ("npm run dev:test", ""), ("npm run serve:build", ""), ("./x", "Run server benchmark"),
                ("./x", "Run the server lint"), ("./x", "Host scan of the network"),
                ("gh run watch 5", "Wait for the owner's CI run"), ("python s.py", "Wait for user sync script"),
                ("python c.py", "Wait for the owner's login, scrape the pages"),
                ("python -m flask db upgrade", ""), ("flask --app x db run", ""),
                ("cat <(python crawl.py) & npm run dev", ""),
                ("npm run build && ./app", "Serve the app"), ("curl -O http://x/big.zip", "Download from the server"),
                ("python tools/import.py", "Run the import on the dev server"), ("", ""), (None, None),
                ("python tools/server_tests.py", ""), ("node server.mjs --test", ""),
                ("gh run watch 1", "Wait for the CI run"), ("node watch.mjs", ""),
                ("python crawl.py", "Wait for the owner's import to finish"),
                ("powershell -File tools/dev.ps1 restart -Api", "Restart the API server"),
                ("until curl localhost; do sleep 2; done", "Wait until the server answers"),
                ("python - <<'E'\nimport x\nE", "Start the server")):
            self.assertFalse(standing_runs.stands(command, about), (command, about))


class LongQuietTests(unittest.TestCase):
    # Bug: «Discuss: Навчальна гра» showed `(>)` for days: its watcher's description named no wait for the owner
    def test_a_command_that_runs_for_hours_in_a_quiet_session_stands(self):
        turn = 1798220629.318  # 2026-12-25T17:43:49.318Z, the job's `updatedAt`
        hours = 3600
        server = {"id": "b3di9kcy2", "kind": "shell", "label": "node learning-game/server.mjs", "startedAt": 1798206119647}
        watch = {"id": "bv7nel11x", "kind": "shell", "label": "node learning-game/watch.mjs", "startedAt": 1798206119652}
        young = {**watch, "startedAt": (turn + 1 * hours) * 1000}
        for run, after, updated, stands in (
                (watch, 3 * hours + 1, "2026-12-25T17:43:49.318Z", True),
                (watch, 3 * hours - 60, "2026-12-25T17:43:49.318Z", False),  # it runs for 7 h, but a turn was 3 h ago at most
                (young, 3 * hours + 1, "2026-12-25T17:43:49.318Z", False),
                ({**watch, "startedAt": None}, 90 * hours, "2026-12-25T17:43:49.318Z", False),
                ({**watch, "startedAt": "1798206119652"}, 90 * hours, "2026-12-25T17:43:49.318Z", False),
                ({**watch, "startedAt": 1798206119}, 90 * hours, "2026-12-25T17:43:49.318Z", False),  # seconds
                (watch, 90 * hours, None, False), (watch, 90 * hours, "soon", False)):
            data = {"inFlight": {"tasks": 2, "kinds": ["local_bash"]}, "fan": [server, run], "updatedAt": updated}
            with self.subTest(run=run, after=after, updated=updated):
                self.assertEqual(standing_runs.only_stands(data, now=turn + after), stands)
                self.assertFalse(standing_runs.only_stands(data))  # the waits and the report clock go by the words alone


if __name__ == "__main__":
    unittest.main()
