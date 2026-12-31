import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "agent-kit" / "hooks" / "windows-traps.py"
SPEC = importlib.util.spec_from_file_location("windows_traps", SCRIPT)
wt = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(wt)

BIG_BODY = "print('товар')\n" * 600


class TrapTests(unittest.TestCase):
    """The command shapes come from failed and working calls of the 2026-11-20/21 sessions."""

    def assertBlocked(self, command, fix):
        self.assertEqual(fix, wt.trap(command))

    def assertPasses(self, command):
        self.assertIsNone(wt.trap(command))
        self.assertIsNone(wt.with_utf8(command))

    def assertFixed(self, command, fixed):
        self.assertIsNone(wt.trap(command))
        self.assertEqual(fixed, wt.with_utf8(command))

    def test_python_without_utf8_mode_gets_it_added(self):
        self.assertFixed("cd data && python script.py", "cd data && python -X utf8 script.py")
        self.assertFixed("python3 -c \"print('x')\"", "python3 -X utf8 -c \"print('x')\"")
        self.assertFixed("t=$(python -c 'import json')", "t=$(python -X utf8 -c 'import json')")
        self.assertFixed("C:/Python313/python.exe x.py", "C:/Python313/python.exe -X utf8 x.py")
        self.assertFixed("PYTHONIOENCODING=utf-8 python - <<'EOF'\nprint('python x')\nEOF",
                         "PYTHONIOENCODING=utf-8 python -X utf8 - <<'EOF'\nprint('python x')\nEOF")
        self.assertFixed("python", "python -X utf8")

    def test_python_path_in_a_variable_assignment_is_left_alone(self):
        self.assertPasses("P=/c/Python313/python.exe; $P x.py")
        self.assertPasses('P="C:/Python313/python.exe" && "$P" x.py')
        self.assertFixed("P=/c/x; /c/Python313/python.exe x.py", "P=/c/x; /c/Python313/python.exe -X utf8 x.py")

    def test_launchers_after_keywords_and_prefixes(self):
        self.assertFixed("for f in *.py; do python $f; done", "for f in *.py; do python -X utf8 $f; done")
        self.assertFixed("if true; then python x.py; fi", "if true; then python -X utf8 x.py; fi")
        self.assertFixed("uv run python x.py", "uv run python -X utf8 x.py")
        self.assertFixed("python3.13 x.py", "python3.13 -X utf8 x.py")
        self.assertFixed("python -X utf8 a.py && python b.py", "python -X utf8 a.py && python -X utf8 b.py")
        self.assertFixed("git log -1 'a; b' && python x.py 'сир'", "git log -1 'a; b' && python -X utf8 x.py 'сир'")

    def test_py_launcher_keeps_its_version_first(self):
        self.assertFixed("py -3.13 x.py", "py -3.13 -X utf8 x.py")
        self.assertFixed("py -V:3.13 -c 'print(1)'", "py -V:3.13 -X utf8 -c 'print(1)'")
        self.assertFixed("py x.py", "py -X utf8 x.py")
        self.assertFixed("python -3 x.py", "python -X utf8 -3 x.py")
        self.assertPasses("py --list")
        self.assertPasses("py -0p")

    def test_quoted_env_values_and_quoted_text(self):
        self.assertFixed('FOO="a b" python x.py', 'FOO="a b" python -X utf8 x.py')
        self.assertFixed("LANG='en US' python x.py", "LANG='en US' python -X utf8 x.py")
        self.assertPasses('echo "cost $5; python is cool"')
        self.assertPasses('git commit -m "Fix $X\npython runs"')
        self.assertFixed('v="$(python x.py)"', 'v="$(python -X utf8 x.py)"')
        self.assertFixed('echo "`python x.py`"', 'echo "`python -X utf8 x.py`"')

    def test_each_launcher_is_judged_alone(self):
        self.assertPasses("PYTHONUTF8=1 python x.py | grep -E foo")
        self.assertPasses("export PYTHONUTF8=1; python x.py")

    def test_pythonutf8_does_not_count_under_isolated_mode(self):
        self.assertPasses("PYTHONUTF8=1 python x.py")
        self.assertFixed("PYTHONUTF8=1 python -I x.py", "PYTHONUTF8=1 python -X utf8 -I x.py")
        self.assertFixed("PYTHONUTF8=1 python -B -I x.py", "PYTHONUTF8=1 python -X utf8 -B -I x.py")

    def test_utf8_mode_passes_including_read_only_inline_python(self):
        self.assertPasses("python -I -X utf8 x.py")
        self.assertPasses("python -X utf8 -I - <<'EOF'\nimport json\nprint('сир')\nEOF")
        self.assertPasses("python -I -X utf8 -c \"print('Морепродукти')\"")

    def test_python_inside_text_is_not_a_launch(self):
        self.assertPasses("cat > notes.md <<'EOF'\npython x.py\nEOF")
        self.assertPasses("which python; pip list")
        self.assertPasses("git commit -m 'fix the python hook'")
        self.assertPasses("grep -rn python3 docs")
        self.assertPasses('echo "done; python is next"')
        self.assertPasses('git commit -m "title\n\npython hook now refuses"')
        self.assertPasses("x=$((1 << n))\npython -I -X utf8 x.py")

    def test_nothing_inside_a_heredoc_is_changed(self):
        # Seen 2026-12-18: the closing line PY became `PY -X utf8`, so the heredoc never closed.
        self.assertPasses("mkdir -p out && cat > out/run.py <<'PY'\nimport sys\npython x.py\nPY\nls out")
        self.assertPasses("cat > run.py <<PY\npy x.py\nPY")
        self.assertPasses('cat > run.py <<"PY"\npy x.py\nPY')
        self.assertPasses("cat > run.py <<-PY\n\tpy x.py\n\tPY\nls")
        self.assertPasses("cat > run.py <<'PY'\r\npy x.py\r\nPY\r\nls")
        self.assertPasses("cat > a.sh <<'python'\npy x.py\npython\ncat > b.sh <<PY\npython y.py\nPY")
        self.assertPasses("cat <<PY - <<'python'\npy x.py\nPY\npython y.py\npython\nls")
        self.assertPasses("cat > run.sh <<\\PY\npython x.py\nPY")
        self.assertPasses("cat > run.sh <<'END OF FILE'\npython x.py\nEND OF FILE")

    def test_a_launcher_next_to_a_heredoc_still_gets_utf8_mode(self):
        self.assertFixed("python a.py; cat > run.py <<'PY'\npy x.py\nPY\npython run.py && py b.py",
                         "python -X utf8 a.py; cat > run.py <<'PY'\npy x.py\nPY\npython -X utf8 run.py && py -X utf8 b.py")
        self.assertFixed("python - <<PY\nprint(1)\nPY\npy", "python -X utf8 - <<PY\nprint(1)\nPY\npy -X utf8")
        self.assertFixed("cat <<PY\nno closing line\npython x.py", "cat <<PY\nno closing line\npython -X utf8 x.py")

    def test_a_timeout_after_a_heredoc_is_still_blocked(self):
        self.assertBlocked("cat > run.py <<'PY'\nx\nPY\ntimeout 5 ls", wt.BASH_TIMEOUT_FIX)
        self.assertPasses("cat > t.txt <<timeout\nx\ntimeout\nls")

    def test_large_heredoc_is_a_trap(self):  # the hook then moves a quoted one (MoveHeredocTests)
        self.assertBlocked("cat > gen.py <<EOF\n" + BIG_BODY + "EOF\npython -I -X utf8 gen.py", wt.HEREDOC_FIX)
        self.assertBlocked("cat > gen.py <<'EOF'\n" + BIG_BODY + "EOF\npython -I -X utf8 gen.py", wt.HEREDOC_FIX)
        self.assertPasses("cat > gen.py <<'EOF'\nprint('товар')\nEOF\npython -I -X utf8 gen.py")

    def test_tmp_inside_python_code_is_blocked(self):
        self.assertBlocked("python -I -X utf8 - <<'EOF'\nopen('/tmp/p01/items.json', 'w')\nEOF", wt.TMP_FIX)
        self.assertBlocked("mkdir -p /tmp/sf01 && cat > /tmp/sf01/d.py <<'EOF'\nopen('/tmp/sf01/d.txt','w')\nEOF",
                           wt.TMP_FIX)
        self.assertBlocked("python -I -X utf8 -c \"open('/tmp/x.json')\"", wt.TMP_FIX)

    # Bug: the job folder variable plus a quoted suffix is a correct path, yet it was refused (retro 2026-12-23).
    def test_the_job_folder_variable_with_a_tmp_suffix_passes(self):
        for code in ("open(os.environ['CLAUDE_JOB_DIR']+'/tmp/edit.py')",
                     "d = os.environ[\"CLAUDE_JOB_DIR\"].replace('\\\\','/') + \"/tmp\"",
                     "open(os.environ.get('CLAUDE_JOB_DIR') + '/tmp/a.json'); os.getenv('CLAUDE_JOB_DIR') + f'/tmp/{n}'"):
            self.assertPasses("python -X utf8 - <<'E'\n" + code + "\nE")
            self.assertPasses("cat > x.py <<'E'\n" + code + "\nE")
        self.assertPasses("python -X utf8 -c \"open(os.environ['CLAUDE_JOB_DIR']+'/tmp/x')\"")

    def test_a_real_slash_tmp_near_the_job_folder_variable_is_still_blocked(self):
        for code in ("open(os.environ['CLAUDE_JOB_DIR']+'/tmp/a'); open('/tmp/b')",
                     "os.path.join(os.environ['CLAUDE_JOB_DIR'], '/tmp/a')", "os.environ['HOME'] + '/tmp/a'",
                     "os.environ.get('CLAUDE_JOB_DIR', '') + '/tmp/a'", "x = 'CLAUDE_JOB_DIR' + '/tmp/a'",
                     "os.environ['CLAUDE_JOB_DIR'].replace('C:/j', '/tmp/x') + '/tmp/a'"):
            self.assertBlocked("python -X utf8 - <<'E'\n" + code + "\nE", wt.TMP_FIX)

    # Bug: a helper with no Write tool was told only to use it.
    def test_the_large_heredoc_refusal_names_a_way_with_no_write_tool(self):
        self.assertIn("with no Write tool", wt.HEREDOC_FIX)
        part = "cat >> gen.py <<'EOF'\n" + BIG_BODY[:wt.HEREDOC_LIMIT - 1] + "\nEOF"
        self.assertPasses(part)

    def test_tmp_as_a_shell_argument_passes(self):
        self.assertPasses("npm ci > /tmp/npmci.log 2>&1; tail -3 /tmp/npmci.log")
        self.assertPasses("python -I -X utf8 /tmp/sf01/dump.py in.json /tmp/sf01/dump.txt")
        self.assertPasses("bash -c \"cd /tmp && ls\"; grep -c '/tmp' f")
        self.assertPasses("git commit -F - <<'EOF'\nno more /tmp paths\nEOF")
        self.assertPasses("python -I -X utf8 - <<'EOF'\nopen('C:/tmp/x')\nEOF")

    def test_timeout_utility_is_blocked(self):
        # Bug: 2026-12-07, a coder's `timeout 170 ... unittest discover` expired and every Claude session died.
        self.assertBlocked("timeout 170 python -I -X utf8 tools/lint.py; timeout 170 python -I -X utf8 -m unittest "
                           "discover tools/tests", wt.BASH_TIMEOUT_FIX)
        self.assertBlocked("timeout 5 python -c 1", wt.BASH_TIMEOUT_FIX)
        self.assertBlocked("cd x && timeout -k 5 60 npm test", wt.BASH_TIMEOUT_FIX)
        self.assertBlocked("npm ci | timeout 30 cat", wt.BASH_TIMEOUT_FIX)
        self.assertBlocked("env A=1 timeout 9 make", wt.BASH_TIMEOUT_FIX)
        self.assertBlocked("A=1 /usr/bin/timeout.exe 9 make", wt.BASH_TIMEOUT_FIX)
        self.assertBlocked("r=$(timeout 9 curl x)", wt.BASH_TIMEOUT_FIX)
        self.assertBlocked("if timeout 9 ping x; then echo ok; fi", wt.BASH_TIMEOUT_FIX)
        self.assertBlocked("timeout", wt.BASH_TIMEOUT_FIX)

    def test_timeout_as_a_flag_or_text_passes(self):
        self.assertPasses("python -I -X utf8 run.py --timeout 5")
        self.assertPasses("curl --connect-timeout 5 http://x/timeout")
        self.assertPasses("grep -rn timeout docs; which timeout")
        self.assertPasses("git commit -m 'ban timeout 170 in hooks'")
        self.assertPasses("TIMEOUT=30 make; sleep 5")
        self.assertPasses("cat > n.md <<'EOF'\ntimeout 170 npm test\nEOF")

    def test_job_tmp_folder_is_not_slash_tmp(self):
        self.assertPasses("python -I -X utf8 - <<'EOF'\nopen('C:/Users/x/.claude/jobs/1/tmp/a.txt')\nEOF")
        self.assertPasses("ls C:/repo/tmp_unused")


class MoveHeredocTests(unittest.TestCase):
    """Retro 2026-12-24: 35 commands a day were refused for a large heredoc and written again."""

    def setUp(self):
        job = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, job, True)
        self.folder = job / "tmp" / "heredocs"
        self.folder.mkdir(parents=True)
        env = mock.patch.dict(os.environ, {"CLAUDE_JOB_DIR": str(job)})
        env.start()
        self.addCleanup(env.stop)
        if not wt.SAFE_PATH.fullmatch(self.folder.as_posix()):
            self.skipTest("the temp folder's path needs quotes")

    def bodies(self):
        return sorted(self.folder.glob("heredoc-*"))

    # protects: Bug
    def test_a_quoted_body_goes_to_a_file_and_the_rest_stays(self):
        moved = wt.move_heredocs("cd x && cat > gen.py <<'EOF' && ls\n" + BIG_BODY + "EOF\npython gen.py")
        path, = self.bodies()
        self.assertEqual(f"cd x && cat > gen.py < {path.as_posix()} && ls\npython gen.py", moved)
        self.assertEqual(BIG_BODY, path.read_bytes().decode("utf-8"))

    # protects: Edge
    def test_shapes_that_keep_their_meaning(self):
        moved = wt.move_heredocs("cat > a.txt <<-\"EOF\"\n" + "\tx\n" * 4000 + "\tEOF\ncat <<'S'\nsmall\nS")
        path, = self.bodies()
        self.assertEqual("x\n" * 4000, path.read_bytes().decode("utf-8"))
        self.assertEqual(f"cat > a.txt < {path.as_posix()}\ncat <<'S'\nsmall\nS", moved)
        commit = wt.move_heredocs("echo 'a\nb'\ngit commit -m \"$(cat <<'EOF'\n" + "text\n" * 2000 + "EOF\n)\"")
        self.assertRegex(commit, r"^echo 'a\nb'\ngit commit -m \"\$\(cat < \S+\n\)\"$")

    # protects: Rule
    def test_a_body_the_shell_expands_or_runs_is_not_moved(self):
        for opener in ("cat > a.py <<EOF", "bash <<'EOF'", "cat <<'EOF' | sh", "ssh host <<'EOF'", "/bin/bash -s <<'EOF'",
                       "powershell -Command - <<'EOF'", "cmd <<'EOF'", '"C:/Program Files/Git/bin/bash.exe" <<\'EOF\'',
                       ". /dev/stdin <<'EOF'", "cat <<'EOF' \\\n  > out.txt",
                       "cat <<'A' - <<'EOF'\nx\nA", "echo \"see <<'EOF'"):
            self.assertIsNone(wt.move_heredocs(opener + "\n" + BIG_BODY + "EOF\n" + "\"" * opener.startswith("echo")), opener)
        self.assertIsNone(wt.move_heredocs("{ cat <<'EOF'\n" + BIG_BODY + "EOF\n} | bash"))
        self.assertEqual([], self.bodies())
        self.assertIsNotNone(wt.move_heredocs("cat > run.sh <<'EOF'\n" + BIG_BODY + "EOF"))

    # protects: Bug - a body of 6900 characters with $$( beside an rm stood on a permission prompt for 8 hours
    def test_a_small_body_claude_code_misreads_goes_to_a_file(self):
        for sign in ("$$('.seg')", "$${x}", "$$[1]", "\\$$('.seg')"):
            moved = wt.move_heredocs(f"cat > e.mjs <<'EOF'\n{sign}\nEOF\nnode e.mjs && rm C:/x/e.mjs")
            path = next(p for p in self.bodies() if p.as_posix() in moved)
            self.assertEqual(sign + "\n", path.read_bytes().decode("utf-8"))
            self.assertEqual(f"cat > e.mjs < {path.as_posix()}\nnode e.mjs && rm C:/x/e.mjs", moved)

    # protects: Rule
    def test_the_rm_check_still_sees_what_it_must(self):
        for command in ("cat > e.sh <<'EOF'\n$$(x)\nrm -rf $J/$b\nEOF\nbash e.sh",  # the body names rm
                        "bash <<'EOF'\n$$(x)\nEOF\nrm x", "cat <<'EOF' | sh\n$$(x)\nEOF\nrm x",
                        "xargs rm -rf <<'EOF'\nC:/x\n$$(x)\nEOF", "read T <<'EOF'\nC:/x $$(x)\nEOF\nrm -f \"$T\"",
                        "cat > l <<'EOF'\nC:/x\n$$(x)\nEOF\nxargs rm < l", "cat > l <<'EOF'\n$$(x)\nEOF\nrm $(cat l)",
                        "while read f; do rm \"$f\"; done <<'EOF'\nC:/x $$(x)\nEOF", "x=$(cat <<'EOF'\n$$(x)\nEOF\n)\neval \"$x\"",
                        "cat > e <<EOF\n$$(x)\nEOF\nrm x", "cat > e <<'EOF'\n$$ $(x) ${y}\nEOF\nrm x"):
            self.assertIsNone(wt.move_heredocs(command), command)
        self.assertEqual([], self.bodies())
        self.assertIsNone(wt.move_heredocs("cat > e <<'EOF'\n$$(x)\nEOF\nfor b in a; do rm -rf $J/$b; done"))
        moved = wt.move_heredocs("cat > e <<'EOF'\n$$(x)\nEOF\nrm -rf /x")
        self.assertTrue(moved.endswith("\nrm -rf /x"), moved)

    # protects: Edge
    def test_a_small_body_moves_only_where_the_command_keeps_its_meaning(self):
        for command in ("cat > run.sh <<\\OUT\ncat > e <<'EOF'\n$$(x)\nEOF\nOUT", "cat > run.sh <<'---'\ncat > e <<'EOF'\n$$(x)\nEOF\n---",
                        "echo it\\'s; echo 'cat <<\"EOF\"\n$$(x)\nEOF\n'", "echo 'cat > e <<\"EOF\"\n$$(x)\nEOF\n'",
                        "# it's\ncat > e <<'EOF'\n$$(x)\nEOF", "cat <<'EOF' | grep x\n$$(x)\nEOF", "git commit -F - <<'EOF' | sh\n$$(x)\nEOF",
                        "git commit -F - <<'EOF'\n$$(x)\nEOF\nrm -rf $J/$b", "git -c core.editor=\"$E\" commit -F - <<'EOF'\n$$(x)\nEOF",
                        "echo \"$(cat <<'EOF'\n$$(x)\nEOF\n)\"", "sh -c \"$(cat <<'EOF'\nrm x $$(x)\nEOF\n)\""):
            self.assertIsNone(wt.move_heredocs(command), command)
        self.assertEqual([], self.bodies())
        for opener in ("cd a && cat > e.mjs <<'EOF'", "mkdir -p x; cat <<'EOF' >> 'e'", "tee e <<'EOF' > /dev/null", "node --version && node - <<'EOF'",
                       "python -X utf8 - <<'EOF' 2>&1", "node <<'EOF' || echo no"):
            moved = wt.move_heredocs(opener + "\n$$(x)\nEOF\nrm C:/x/e")
            self.assertIsNotNone(moved, opener)
            self.assertNotIn("$$(", moved)
        for path in self.bodies():
            path.unlink()
        self.assertIsNotNone(wt.move_heredocs("cat > e <<'EOF'\r\n$$(x)\r\nEOF\r\n"))
        self.assertEqual(b"$$(x)\n", self.bodies()[0].read_bytes())

    # protects: Bug - a commit message that told of the sign and of rm stood on a permission prompt
    def test_a_commit_message_goes_to_a_file_also_when_it_names_rm(self):
        text = "A command with $$(x) and an rm beside it"
        for start, end in (("git add -A && git commit -q -F - <<'EOF'\n", "\nEOF\ngit log -1"), ("git commit --file=- <<'EOF'\n", "\nEOF"),
                           ("git commit -am \"$(cat <<'EOF'\n", "\nEOF\n)\" && git log -1"), ("git -C a/b commit -m \"$(cat <<'EOF'\n", "\nEOF\n)\"")):
            moved = wt.move_heredocs(start + text + end)
            self.assertIsNotNone(moved, start)
            path = next(p for p in self.bodies() if p.as_posix() in moved)
            self.assertEqual(text + "\n", path.read_bytes().decode("utf-8"))
            self.assertEqual(start.split("<<")[0] + "< " + path.as_posix() + end.replace("\nEOF", ""), moved)

    # protects: Edge
    def test_a_misread_body_that_cannot_move_does_not_stop_a_large_one(self):
        moved = wt.move_heredocs("cat > a <<'EOF'\n" + BIG_BODY + "EOF\ncat > b <<X\n$$(x)\nX")
        self.assertEqual(1, len(self.bodies()))
        self.assertTrue(moved.endswith("\ncat > b <<X\n$$(x)\nX"), moved)

    # protects: Flow
    @unittest.skipUnless(sys.platform == "win32", "the hook acts only on Windows")
    def test_the_hook_moves_a_misread_body_only_where_nobody_is_asked(self):
        call = {"tool_name": "Bash", "tool_input": {"command": "cat > e <<'EOF'\n$$(x)\nEOF\nrm C:/x/e"}}
        for mode, changed in (("bypassPermissions", True), ("default", False), ("auto", False)):
            run = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(dict(call, permission_mode=mode)).encode("utf-8"),
                                 capture_output=True)
            self.assertEqual(changed, b"updatedInput" in run.stdout, mode)
            self.assertNotIn(b"permissionDecision", run.stdout)

    # protects: Edge
    def test_a_moved_body_older_than_a_day_is_deleted(self):
        old, fresh, other = (self.folder / name for name in ("heredoc-a.txt", "heredoc-b.txt", "notes.txt"))
        for path in (old, fresh, other):
            path.write_text("x", encoding="utf-8")
        for path in (old, other):
            os.utime(path, (time.time() - 90000,) * 2)
        wt.move_heredocs("cat > a.py <<'EOF'\n" + BIG_BODY + "EOF")
        self.assertEqual([False, True, True], [path.exists() for path in (old, fresh, other)])

    # protects: Flow
    @unittest.skipUnless(sys.platform == "win32", "the hook acts only on Windows")
    def test_the_hook_changes_the_call_with_no_permission_decision_and_bash_runs_it(self):
        body = "# " + "x" * 8000 + "\nprint('сир', '$HOME')\n"
        call = {"tool_name": "Bash", "tool_input": {"command": "timeout 60 python - <<'EOF'\n" + body + "EOF"},
                "permission_mode": "bypassPermissions"}

        def hook():
            run = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(call).encode("utf-8"), capture_output=True)
            return json.loads(run.stdout.decode("utf-8"))["hookSpecificOutput"]
        output = hook()
        path, = self.bodies()
        self.assertNotIn("permissionDecision", output)
        self.assertEqual({"command": f"python -X utf8 - < {path.as_posix()}", "timeout": 60000}, output["updatedInput"])
        bash = Path("C:/Program Files/Git/bin/bash.exe")
        if bash.exists():
            run = subprocess.run([str(bash), "-c", output["updatedInput"]["command"]], capture_output=True, timeout=60)
            self.assertEqual("сир $HOME", run.stdout.decode("utf-8").strip(), run.stderr)
        call["tool_input"]["command"] = "python - <<'EOF'\nopen('/tmp/x')\n" + body + "EOF"
        self.assertEqual("deny", hook()["permissionDecision"])
        call["tool_input"]["command"] = "python - <<'EOF'\n" + body + "EOF"
        self.assertIn("updatedInput", hook())
        call["permission_mode"] = "default"  # a prompt would show the file's name, not the code
        self.assertEqual("deny", hook()["permissionDecision"])


class PowerShellBinTests(unittest.TestCase):
    """The failed shape comes from L: Prishch, 2026-11-26: a merge clean-up ran dev-kit-app in PowerShell."""

    def assertBlocked(self, command, name):
        self.assertEqual(wt.BIN_FIX.format(name=name), wt.powershell_trap(command))

    def assertPasses(self, command):
        self.assertIsNone(wt.powershell_trap(command))

    def test_plugin_bin_commands_are_blocked(self):
        self.assertBlocked("dev-kit-app stop --project C:/repo/.claude/worktrees/x 2>$null", "dev-kit-app")
        self.assertBlocked("Set-Location C:/repo; dev-kit-sessions end --id ab12", "dev-kit-sessions")
        self.assertBlocked("rules-kit parts x", "rules-kit")
        self.assertBlocked("spend-kit-api report | Select-Object -First 3", "spend-kit-api")
        self.assertBlocked("& 'C:/Users/x/.claude/plugins/cache/dev-kit/bin/dev-kit-bans' check C:/repo", "dev-kit-bans")
        self.assertBlocked("if ($?) { web-kit-shot http://x }", "web-kit-shot")
        self.assertBlocked("git pull\nunity-kit-gif a.mp4", "unity-kit-gif")
        self.assertBlocked("$out = dev-kit-app status 2>&1", "dev-kit-app")
        self.assertPasses("$name = 'dev-kit-app'")

    def test_plugin_bin_command_wrapped_in_bash_c_is_blocked(self):
        for command, name in (("Invoke-Expression 'bash -c \"dev-kit-sessions archive --id ab\"'", "dev-kit-sessions"),
                              ("bash -c 'cd /c/repo && rules-kit parts x'", "rules-kit"),
                              ("& 'C:/Program Files/Git/usr/bin/bash.exe' -c \"dev-kit-app stop\"", "dev-kit-app")):
            self.assertEqual(wt.BASH_C_FIX.format(name=name), wt.powershell_trap(command))
        self.assertPasses("bash -c 'git status'")
        self.assertPasses("bash -c 'cat plugins/dev-kit/bin/dev-kit-app'")

    def test_every_plugin_bin_file_is_covered(self):
        bins = [p.name for p in (SCRIPT.parents[2]).glob("*/bin/*") if p.is_file() and not p.suffix]
        self.assertTrue(bins)
        for name in bins:
            self.assertBlocked(name + " --help", name)

    def test_names_as_text_or_arguments_pass(self):
        self.assertPasses("git commit -m 'run dev-kit-app in Bash; dev-kit-sessions too'")
        self.assertPasses('Write-Output "x; dev-kit-app stop"')
        self.assertPasses("Get-ChildItem plugins/dev-kit/bin")
        self.assertPasses("Get-Content plugins/dev-kit/bin/dev-kit-app")
        self.assertPasses("python -X utf8 plugins/dev-kit/scripts/sessions.py others")
        self.assertPasses("cmd /c rmdir \"C:\\repo\\.claude\\worktrees\\x\\node_modules\"")
        self.assertPasses("git worktree remove C:/repo/.claude/worktrees/dev-kit-app")
        self.assertPasses("Set-Location plugins/dev-kit; git status")
        self.assertPasses("$p = @'\nIt's done.\ndev-kit-app stop --project x\n'@\nclaude --bg --name 'M: x' -- $p")
        self.assertPasses("git commit -m @\"\nfix\ndev-kit-sessions end now in Bash\n\"@")
        self.assertBlocked("$p = @'\nnote\n'@; dev-kit-app stop", "dev-kit-app")

    def test_timeout_utility_is_blocked(self):
        for command in ("timeout 5 python -c 1", "timeout.exe /t 5", "Set-Location x; timeout /t 3 /nobreak",
                        "& 'C:/Program Files/Git/usr/bin/timeout.exe' 9 npm test", "$r = timeout 9 git fetch"):
            self.assertEqual(wt.PS_TIMEOUT_FIX, wt.powershell_trap(command), command)

    def test_timeout_as_a_parameter_or_text_passes(self):
        self.assertPasses("Invoke-WebRequest http://x -TimeoutSec 30")
        self.assertPasses("Start-Sleep -Seconds 5")
        self.assertPasses("$timeout = 5; @{ timeout = 5 }; @{timeout=5}")
        self.assertPasses("Write-Output 'timeout 170 npm test'")
        self.assertPasses("git log --grep=timeout; docker run -e MODE=timeout x")
        self.assertPasses("python -X utf8 run.py --timeout 5")

    def test_timeout_in_a_quoted_string_passes(self):
        """The refused shape comes from Job a102517b: a wait loop printed "TIMEOUT" inside a block."""
        self.assertPasses("while($x){ Start-Sleep 30 }; if((Get-Date) -ge $end){ \"TIMEOUT\"; $s }")
        self.assertPasses('"timeout"; Write-Output "a; timeout 5"')
        self.assertPasses("$r | Select-String 'timeout'")
        self.assertEqual(wt.PS_TIMEOUT_FIX, wt.powershell_trap("& \"timeout\" 5"))

    def test_bash_checks_do_not_apply_to_powershell(self):
        self.assertPasses("python x.py")


@unittest.skipUnless(sys.platform == "win32", "the hook acts only on Windows")
class HookTests(unittest.TestCase):
    def run_hook(self, command, tool="Bash"):
        call = {"tool_name": tool, "tool_input": {"command": command}}
        result = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(call).encode("utf-8"),
                                capture_output=True)
        self.assertEqual(0, result.returncode, result.stderr.decode("utf-8", "replace"))
        return result.stdout.decode("utf-8")

    def test_adds_utf8_mode_without_a_permission_decision(self):
        call = {"tool_name": "Bash", "tool_input": {"command": "python x.py 'сир'", "timeout": 5000,
                                                    "description": "Run"}}
        result = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(call).encode("utf-8"),
                                capture_output=True)
        output = json.loads(result.stdout.decode("utf-8"))["hookSpecificOutput"]
        self.assertNotIn("permissionDecision", output)
        self.assertEqual({"command": "python -X utf8 x.py 'сир'", "timeout": 5000, "description": "Run"},
                         output["updatedInput"])

    def test_a_refused_trap_wins_over_the_fix(self):
        output = json.loads(self.run_hook("python - <<'EOF'\nopen('/tmp/x')\nEOF"))["hookSpecificOutput"]
        self.assertEqual("deny", output["permissionDecision"])
        self.assertNotIn("updatedInput", output)

    def test_silent_on_a_working_command(self):
        self.assertEqual("", self.run_hook("python -I -X utf8 x.py"))

    def test_denies_a_plugin_bin_command_in_powershell_only(self):
        output = json.loads(self.run_hook("dev-kit-app stop --project x", "PowerShell"))["hookSpecificOutput"]
        self.assertEqual("deny", output["permissionDecision"])
        self.assertIn("Bash tool", output["permissionDecisionReason"])
        self.assertEqual("", self.run_hook("dev-kit-app stop --project x"))
        self.assertEqual("", self.run_hook("python x.py", "PowerShell"))

    def moved(self, command, **more):
        return wt.without_timeout({"command": command, **more})

    def test_a_leading_timeout_moves_into_the_tool_parameter(self):
        # Retro 2026-12-18: each refusal of such a command cost a retry.
        call = {"tool_name": "Bash", "tool_input": {"command": "cd C:/x && timeout 5 python run.py 2>&1 | tail -3"}}
        result = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(call).encode("utf-8"),
                                capture_output=True)
        output = json.loads(result.stdout.decode("utf-8"))["hookSpecificOutput"]
        self.assertNotIn("permissionDecision", output)
        self.assertEqual({"command": "cd C:/x && python -X utf8 run.py 2>&1 | tail -3", "timeout": 5000},
                         output["updatedInput"])
        self.assertEqual(("npm test", 120000), tuple(self.moved("timeout -k 5 --foreground 2m npm test").values()))
        self.assertEqual("bash -c 'a; b'", self.moved("/usr/bin/timeout 9 bash -c 'a; b'")["command"])
        self.assertEqual(5000, self.moved("timeout 9 make", timeout=5000)["timeout"])
        self.assertEqual(9000, self.moved("timeout 9 make", timeout=60000)["timeout"])

    def test_a_timeout_the_parameter_cannot_replace_is_still_refused(self):
        for command in ("timeout 9 a; b", "timeout 9 a && b", "timeout 9 a || b", "timeout 9 a & b", "timeout 9 a\nb",
                        "x; timeout 9 a", "timeout 0 a", "timeout 900 a", "timeout $T a", "timeout 9"):
            self.assertIsNone(self.moved(command), command)
            self.assertEqual(wt.BASH_TIMEOUT_FIX, wt.trap(command), command)
        self.assertIsNone(self.moved("timeout 9 a", run_in_background=True))
        output = json.loads(self.run_hook("timeout 9 xargs timeout 5 make"))["hookSpecificOutput"]
        self.assertEqual("deny", output["permissionDecision"])

    def test_denies_the_timeout_utility_and_names_the_tool_parameter(self):
        output = json.loads(self.run_hook("timeout 5 python -c 1; ls"))["hookSpecificOutput"]
        self.assertEqual("deny", output["permissionDecision"])
        self.assertIn("Bash tool its own timeout parameter", output["permissionDecisionReason"])
        self.assertNotIn("updatedInput", output)
        self.assertEqual("", self.run_hook("python -I -X utf8 run.py --timeout 5"))

    def test_silent_on_bad_input(self):
        result = subprocess.run([sys.executable, str(SCRIPT)], input=b"not json", capture_output=True)
        self.assertEqual((0, b""), (result.returncode, result.stdout))


if __name__ == "__main__":
    unittest.main()
