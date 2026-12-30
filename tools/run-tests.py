"""Full run of tools/tests: each test file in its own process with a time limit.

A file that runs past its limit is stopped with its whole process tree and named in the result, so one hanging test
can no longer hang the whole run unseen. With little free memory fewer files run at once (never none): several full runs
together took the memory of the PC, and Claude closed idle sessions. No file is left out. Output goes to temp files, not pipes: a leftover grandchild that keeps a pipe
open cannot block the run.

Usage: python -I -X utf8 tools/run-tests.py [--jobs N] [--limit SEC] [pattern ...]
"""
import argparse
import ctypes
import os
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

TESTS = Path(__file__).resolve().parent / "tests"
KEEP_FREE_MB = 1536  # as pc-kit's pc_memory.py keeps free after a start
FILE_MB = 300  # one test file with the processes it starts (6 at once: up to 2 GB, 2026-12-30)
GROW_SEC = 10  # a file just started has not taken its memory yet


def free_mb():
    """Free physical memory in MB, None when it cannot be read."""
    if os.name != "nt":
        return None

    class Status(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(f"n{i}", ctypes.c_ulonglong) for i in range(7)]
    status = Status()
    status.length = ctypes.sizeof(status)
    return int(status.n1 // 1048576) if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)) else None


class Gate:
    """Lets a file start when memory allows, or when no other file runs."""

    def __init__(self, free=free_mb, pause=2):
        self.free, self.pause, self.lock, self.running, self.starts, self.waited = free, pause, threading.Lock(), 0, {}, False

    def try_enter(self):
        with self.lock:
            now = time.monotonic()
            growing = sum(1 for t in self.starts.values() if now - t < GROW_SEC)
            free = self.free() if self.running else None
            if free is not None and free - FILE_MB * (growing + 1) < KEEP_FREE_MB:
                if not self.waited:
                    print(f"little free memory ({free} MB): fewer files at once", flush=True)
                self.waited = True
                return False
            self.running += 1
            self.starts[threading.get_ident()] = now
            return True

    def __enter__(self):
        while not self.try_enter():
            time.sleep(self.pause)

    def __exit__(self, *_):
        with self.lock:
            self.running -= 1
            self.starts.pop(threading.get_ident(), None)  # an ended file takes no memory


def kill_tree(pid):
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True, stdin=subprocess.DEVNULL)
    else:
        try:
            os.killpg(pid, 9)
        except OSError:
            pass


def run_file(path, limit, gate):
    with gate, tempfile.TemporaryFile() as out:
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
    bad, gate = [], Gate()
    # The watcher tests start PowerShell and run for minutes: start them first so they do not end the run alone.
    files.sort(key=lambda f: ("servers" not in f.name, f.name))
    with ThreadPoolExecutor(max_workers=max(1, a.jobs)) as pool:
        for done in as_completed([pool.submit(run_file, f, a.limit, gate) for f in files]):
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
