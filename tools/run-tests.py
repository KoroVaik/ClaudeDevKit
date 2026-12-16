"""Full run of tools/tests: each test file in its own process with a time limit.

A file that runs past its limit is stopped with its whole process tree and named in the result, so one hanging test
can no longer hang the whole run unseen. Output goes to temp files, not pipes: a leftover grandchild that keeps a pipe
open cannot block the run.

Usage: python -I -X utf8 tools/run-tests.py [--jobs N] [--limit SEC] [pattern ...]
"""
import argparse
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

TESTS = Path(__file__).resolve().parent / "tests"


def kill_tree(pid):
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True, stdin=subprocess.DEVNULL)
    else:
        try:
            os.killpg(pid, 9)
        except OSError:
            pass


def run_file(path, limit):
    with tempfile.TemporaryFile() as out:
        extra = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
        started = time.monotonic()
        proc = subprocess.Popen([sys.executable, "-I", "-X", "utf8", "-m", "unittest", "discover", "-s", str(TESTS),
                                 "-p", path.name], stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, **extra)
        try:
            proc.wait(timeout=limit)
            status = "ok" if proc.returncode == 0 else "FAIL"
        except subprocess.TimeoutExpired:
            kill_tree(proc.pid)
            try:
                proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                pass
            status = "TIMEOUT"
        took = time.monotonic() - started
        out.seek(0)
        text = out.read().decode("utf-8", "replace")
    return path.stem, status, took, text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--limit", type=int, default=600, help="seconds one test file may run")
    ap.add_argument("patterns", nargs="*", help="test file names or parts of them; all files when none")
    a = ap.parse_args()
    files = sorted(TESTS.glob("test_*.py"))
    if a.patterns:
        files = [f for f in files if any(p in f.name for p in a.patterns)]
    started = time.monotonic()
    bad = []
    # The watcher tests start PowerShell and run for minutes: start them first so they do not end the run alone.
    files.sort(key=lambda f: ("servers" not in f.name, f.name))
    with ThreadPoolExecutor(max_workers=max(1, a.jobs)) as pool:
        for done in as_completed([pool.submit(run_file, f, a.limit) for f in files]):
            name, status, took, text = done.result()
            print(f"{status:7} {took:6.1f}s {name}", flush=True)
            if status != "ok":
                bad.append((name, status, text))
    for name, status, text in bad:
        print(f"\n===== {status} {name} =====\n{text[-6000:]}", flush=True)
    verdict = "OK" if not bad else f"FAILED: {', '.join(f'{n} ({s})' for n, s, _ in bad)}"
    print(f"\n{len(files)} files in {time.monotonic() - started:.0f}s - {verdict}", flush=True)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
