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
        self.assertRefused('if true; then rm -rf $X; fi')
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

    def test_two_joined_variables_are_refused_without_a_recursive_flag(self):
        # Claude Code 2.1.352 holds each of these (headless runs, 2026-12-18).
        self.assertRefused('J=C:/x; for b in a b; do rm $J/$b; done')
        self.assertRefused('for b in a b; do rm -f "$J/$b"; done')
        self.assertRefused('rm -f "${J}/${b}"')
        self.assertRefused('rm -f "$J"/"$b"')
        self.assertRefused('rm -f $J/$b.txt')
        self.assertRefused('rm -f "$J//$b"')
        self.assertRefused('rm -f "$J/$(basename $b)"')

    def test_variables_claude_code_lets_run_without_a_recursive_flag_pass(self):
        # The same runs: none of these was held.
        self.assertPasses('rm -f "$J/x.txt"')
        self.assertPasses('rm -f $J/sub/$b')
        self.assertPasses('rm -f $J/x$b')
        self.assertPasses('for f in a b; do rm -f "$f"; done')

    def test_rmdir_of_one_variable_passes_and_its_neighbours_do_not(self):
        self.assertPasses('rmdir "$d"')
        self.assertPasses('for f in a; do rmdir ${f} 2>/dev/null; done')
        self.assertRefused('rmdir $J/$b')
        self.assertRefused('rmdir "$J/x"')
        self.assertRefused('rmdir "$a" "$b"')
        self.assertRefused('rmdir /s $d')
        self.assertRefused('rmdir -Recurse $d')
        self.assertRefused('rmdir -p "$d"')
        self.assertRefused('rmdir "$(pwd)"')
        self.assertRefused("bash -c 'rmdir $d'")

    def test_guarded_variables_pass_only_when_all_are_and_without_a_recursive_flag(self):
        self.assertPasses('rm -f "${J:?}"/"${b:?}"')
        self.assertPasses('rm "${J:?}/${b:?}"')
        self.assertRefused('rm -f "${J:?}"/"$b"')
        self.assertRefused('rm -f "$J"/"${b:?}"')
        self.assertRefused('rm -rf "${J:?}"/"${b:?}"')
        self.assertRefused('rm -f "${J:?}"/*')
        self.assertRefused('rm -f "${J:?}"/a?')
        self.assertRefused('rm "-rf" "${J:?}"/"${b:?}"')
        self.assertRefused('rm -f "${J:?}"/"${b:?}" \\\n  -r')
        self.assertRefused('rm $OPT "${J:?}/${b:?}"')

    BODY = 'rm -rf $J/$b\n'

    def test_a_heredoc_only_written_to_a_file_passes(self):
        self.assertPasses("cat > clean.txt <<'EOF'\n" + self.BODY + 'EOF')
        self.assertPasses('cd x && cat <<EOF >> "$T/notes.md"\n' + self.BODY + 'EOF\ngit status')
        self.assertPasses("tee -a notes.md <<'EOF' > /dev/null\n" + self.BODY + 'EOF')
        self.assertPasses("cat > clean.sh <<'EOF'\n" + self.BODY + 'EOF')
        self.assertPasses("cat > a.md <<'EOF'\nx $(rm -rf $X) `rm -rf $X`\nEOF")

    def test_a_heredoc_that_may_run_is_refused(self):
        self.assertRefused("bash <<'EOF'\n" + self.BODY + 'EOF')
        self.assertRefused("ssh host <<'EOF'\n" + self.BODY + 'EOF')
        self.assertRefused("cat <<'EOF' | bash\n" + self.BODY + 'EOF')
        self.assertRefused("cat <<'EOF'\n" + self.BODY + 'EOF')
        self.assertRefused("tee a.sh <<'EOF' | sh\n" + self.BODY + 'EOF')
        self.assertRefused("cat > >(bash) <<'EOF'\n" + self.BODY + 'EOF')
        self.assertRefused("cat > /dev/stdout <<'EOF'\n" + self.BODY + 'EOF')
        self.assertRefused("cat > a.sh <<'EOF'\n" + self.BODY + 'EOF\nbash a.sh')
        self.assertRefused("cat > a.sh <<'EOF'\n" + self.BODY + 'EOF\n./a.sh')
        self.assertRefused("cat > a.sh <<'EOF'\n" + self.BODY + 'EOF\n. ./*.sh')
        self.assertRefused("cat > a.sh <<'EOF' && /bin/bash *.sh\n" + self.BODY + 'EOF')

    def test_a_heredoc_beside_a_command_that_may_run_its_file_is_refused(self):
        def written(file, then):
            return "cat > %s <<'EOF'\n%sEOF\n%s" % (file, self.BODY, then)
        self.assertPasses(written('msg.txt', 'git add -A && git commit -F msg.txt 2>&1 | tail -3'))
        self.assertPasses('T=C:/x\n' + written('"$T/a.md"', 'echo "saved; $T"'))
        self.assertRefused(written('Makefile', 'make clean'))
        self.assertRefused(written('package.json', 'npm run clean'))
        self.assertRefused(written('.git/hooks/pre-commit', 'git commit -m x'))
        self.assertRefused('cd .husky && ' + written('x', 'git commit -m x'))
        self.assertRefused('F=C:/x/a.sh\n' + written('"$F"', 'chmod +x "${F}" && "${F}"'))
        self.assertRefused(written('t/a.sh', 'for s in t/*.sh; do "$s"; done'))
        self.assertRefused(written('a.sh', 'echo $(./a*)'))
        self.assertRefused(written('/proc/self/fd/1', ''))

    def test_an_open_heredoc_that_expands_the_rm_is_refused(self):
        self.assertRefused('cat > a.md <<EOF\n$(rm -rf $X)\nEOF')
        self.assertRefused('cat > a.md <<EOF\n`rm -rf $X`\nEOF')

    def test_an_rm_outside_the_written_heredoc_is_refused(self):
        self.assertRefused("cat > a.md <<'EOF'\nhi\nEOF\nrm -rf $X")
        self.assertRefused("cat > a.md <<'EOF'; rm -rf $X\nhi\nEOF")
        self.assertRefused("# cat > a.md <<'EOF'\nrm -rf $X\nEOF")
        self.assertRefused("echo 'x\ncat > a.md <<EOF\n'; rm -rf $X\nEOF")
        self.assertRefused("cat > a.md <<'EOF'\nhi\nrm -rf $X")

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
