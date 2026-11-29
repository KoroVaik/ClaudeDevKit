"""A time limit on every test of the suite, so one hung test cannot hang the whole run.

`unittest discover` imports every test module before it runs any test, so importing this module arms the limit for
all of them, with the repo's usual command. A test still running after TEST_LIMIT_SEC seconds makes the run stop:
faulthandler prints every thread's stack (the hung test's name is in it) and the process exits with an error.
Env DEV_KIT_TEST_LIMIT_SEC overrides the limit; 0 turns it off.
"""
import faulthandler
import os
import sys
import unittest

TEST_LIMIT_SEC = int(os.environ.get("DEV_KIT_TEST_LIMIT_SEC", "180"))

_run = unittest.TestCase.run


def _run_with_limit(self, result=None):
    if TEST_LIMIT_SEC <= 0:
        return _run(self, result)
    faulthandler.dump_traceback_later(TEST_LIMIT_SEC, exit=True, file=sys.__stderr__)
    try:
        return _run(self, result)
    finally:
        faulthandler.cancel_dump_traceback_later()


if not getattr(unittest.TestCase.run, "_time_limited", False):
    _run_with_limit._time_limited = True
    unittest.TestCase.run = _run_with_limit


class TimeLimitTest(unittest.TestCase):
    # protects: Rule
    def test_every_test_runs_under_the_limit(self):
        self.assertTrue(getattr(unittest.TestCase.run, "_time_limited", False) or TEST_LIMIT_SEC <= 0)


if __name__ == "__main__":
    unittest.main()
