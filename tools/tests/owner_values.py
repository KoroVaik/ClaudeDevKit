"""Point the plugins' user values (env DEV_KIT_OVERRIDES) at the owner's fixture or at a missing file, for one test.

    use_owner(testcase)    the owner's values (`fixtures/owner-overrides.json`): the tests written for his rules
    use_neutral(testcase)  no overrides: the plugins' neutral base values
Subprocess hooks inherit the variable from os.environ; it is restored at the test's cleanup."""
import os
from pathlib import Path
from unittest import mock

ENV = "DEV_KIT_OVERRIDES"
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "owner-overrides.json"


def _use(testcase, path):
    patcher = mock.patch.dict(os.environ, {ENV: str(path)})
    patcher.start()
    testcase.addCleanup(patcher.stop)


def use_owner(testcase):
    _use(testcase, FIXTURE)


def use_neutral(testcase):
    _use(testcase, FIXTURE.parent / "no-such-overrides.json")
