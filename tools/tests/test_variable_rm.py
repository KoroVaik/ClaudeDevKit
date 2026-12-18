import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "agent-kit" / "hooks" / "variable-rm.py"
SPEC = importlib.util.spec_from_file_location("variable_rm", SCRIPT)
vr = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(vr)


class VariableRmTests(unittest.TestCase):
    def assertRefused(self, command):
        self.assertIsNotNone(vr.variable_rm(command), command)

    def assertPasses(self, command):
        self.assertIsNone(vr.variable_rm(command), command)

    def test_the_seen_commands_are_refused(self):
        # Bug: a background Manager in Zhratva (2026-12-04) sat about 2 minutes on Claude Code's permission prompt for this.
        self.assertRefused("J=/c/x/tmp/boards; for b in a b; do rm -rf $J/$b; web-kit-shot --out $J/$b; done")
        # Bug: the first Manager of this fix hung on the same rm inside a quoted claude -p prompt.
        self.assertRefused("claude -p 'Run: J=./a; b=one; rm -rf $J/$b   then report'")

    def test_variable_targets_are_refused(self):
        self.assertRefused('rm -rf "$DIR"/*')
        self.assertRefused('rm -rf "${J:?}"/"${b:?}"')
        self.assertRefused('rm -r -f $T')
        self.assertRefused('rm --recursive --force "$TMPDIR/mnt"')
        self.assertRefused('rm -rf "$(pwd)"')
        self.assertRefused('rm -fR `pwd`/x')
        self.assertRefused('cd x && rm -rf $OUT && mkdir $OUT')
        self.assertRefused('sudo rm -rf $X')
        self.assertRefused('rmdir $D')
        self.assertRefused('if true; then rm -rf $X; fi')
        self.assertRefused('cat > clean.sh <<EOF\nrm -rf $X\nEOF')
        self.assertRefused('rm -rf ./$x')
        self.assertRefused('rm -rf ~/$x')
        self.assertRefused('env X=1 rm -rf $X')
        self.assertRefused('sudo -u u rm -rf $X')
        self.assertRefused('rm -rf -- "$X"')

    def test_a_timeout_before_the_rm_does_not_hide_it(self):
        # windows-traps takes the timeout out and lets the rest run, so this guard must see through it.
        self.assertIsNotNone(vr.variable_rm("timeout 60 rm -rf $D"))
        self.assertIsNotNone(vr.variable_rm("cd x && timeout -k 5 60s rm -rf $D"))

    def test_glob_targets_are_refused(self):
        # Bug: a Zhratva Manager (2026-12-17) got a permission prompt in bypassPermissions for this.
        self.assertRefused('cd C:/x && python a.py; rm -f shots/*')
        self.assertRefused('rm C:/x/*.png')
        self.assertRefused('rm -f a.[ch]')

    def test_safe_or_unrelated_commands_pass(self):
        self.assertPasses("find C:/x -maxdepth 1 -name '*.png' -delete")
        self.assertPasses('git commit -m "rm stale *.png"')
        self.assertPasses("echo 'rm tmp/*'")
        self.assertPasses('ls *.png')
        self.assertPasses('rm -rf /c/Users/korov/.claude/jobs/abc/tmp/boards/x')
        self.assertPasses('rm -rf build dist')
        self.assertPasses('rm -f "$tmpfile"')
        self.assertPasses('rm $f')
        self.assertPasses('git rm -r $old')
        self.assertPasses('find . -name x -exec rm -rf {} +')
        self.assertPasses('echo "$X" | grep rm')
        self.assertPasses('python -X utf8 -c "import shutil; shutil.rmtree(p)"')
        self.assertPasses('ls charm -rf $X')


class HookOutputTests(unittest.TestCase):
    def run_hook(self, command):
        call = {"tool_name": "Bash", "tool_input": {"command": command}}
        done = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT)], input=json.dumps(call).encode("utf-8"),
                              capture_output=True, timeout=30)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.decode("utf-8")

    def test_refusal_names_the_working_forms(self):
        out = json.loads(self.run_hook("for b in a; do rm -rf $J/$b; done"))["hookSpecificOutput"]
        self.assertEqual(out["permissionDecision"], "deny")
        self.assertIn("literal absolute path", out["permissionDecisionReason"])
        self.assertIn("shutil.rmtree", out["permissionDecisionReason"])

    def test_safe_command_prints_nothing(self):
        self.assertEqual(self.run_hook("rm -rf build"), "")

    def test_bad_input_prints_nothing(self):
        done = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT)], input=b"not json", capture_output=True,
                              timeout=30)
        self.assertEqual((done.returncode, done.stdout), (0, b""))


if __name__ == "__main__":
    unittest.main()
