"""tools/run-tests.py: with little free memory fewer test files run at once, never none, and every file runs."""
import contextlib
import importlib.util
import io
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("run_tests", Path(__file__).resolve().parents[1] / "run-tests.py")
RUN = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUN)


class GateTest(unittest.TestCase):
    def most_at_once(self, free):
        gate, lock, now, most, done = RUN.Gate(lambda: free, pause=0.01), threading.Lock(), [0], [0], []

        def work(n):
            with gate:
                with lock:
                    now[0] += 1
                    most[0] = max(most[0], now[0])
                time.sleep(0.05)
                with lock:
                    now[0] -= 1
                done.append(n)
        with contextlib.redirect_stdout(io.StringIO()), ThreadPoolExecutor(6) as pool:
            list(pool.map(work, range(8)))
        self.assertEqual(list(range(8)), sorted(done))
        return most[0]

    # protects: Bug
    def test_little_memory_runs_one_file_at_a_time_and_skips_none(self):
        # 2026-12-30: full runs of three sessions at once took the memory and Claude closed idle leads.
        self.assertEqual(1, self.most_at_once(900))

    # protects: Rule
    def test_enough_or_unknown_memory_runs_all_jobs(self):
        self.assertEqual((6, 6), (self.most_at_once(20000), self.most_at_once(None)))

    # protects: Edge
    def test_ended_files_do_not_count_as_growing(self):
        gate = RUN.Gate(lambda: RUN.KEEP_FREE_MB + 2 * RUN.FILE_MB)
        for _ in range(20):
            with gate:
                pass
        with gate:
            self.assertFalse(gate.waited)
            self.assertEqual(1, len(gate.starts))


if __name__ == "__main__":
    unittest.main()
