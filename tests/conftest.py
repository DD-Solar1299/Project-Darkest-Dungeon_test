"""Shared by all tests: delete closed windows, and run one part of the suite when CI asks for it.

DD_TEST_PART="2/4" runs the second of four parts. DD_TEST_LIST names a file that gets the ids of all tests and of
the tests in this part, so that scripts/check_test_parts.py can prove that the parts together ran every test.
"""
import gc
import json
import os
from pathlib import Path
import sys

import pytest


def _windows():
    """Top-level widgets that are alive now, or none when no test has loaded Qt yet."""
    widgets = sys.modules.get("PySide6.QtWidgets")
    app = widgets and widgets.QApplication.instance()
    return app.topLevelWidgets() if app else []


@pytest.fixture(autouse=True)
def delete_closed_windows():
    """Delete the main windows this test closed. Open windows are left alone: their workers may still run."""
    before = {id(window) for window in _windows()}
    yield
    if any(id(w) not in before for w in _windows()):
        sys.modules["PySide6.QtWidgets"].QApplication.processEvents()     # calls still queued need their window
    closed = [w for w in _windows() if id(w) not in before and w.parent() is None and not w.isVisible()
              and isinstance(w, sys.modules["PySide6.QtWidgets"].QMainWindow)]
    if closed:
        import shiboken6
        for window in closed:
            if shiboken6.isValid(window):
                shiboken6.delete(window)
        del window
        closed.clear()
        gc.collect()


@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(config, items):
    part = os.environ.get("DD_TEST_PART")
    if not part:
        return
    number, count = map(int, part.split("/"))
    if not 1 <= number <= count:
        raise pytest.UsageError(f"DD_TEST_PART must be like 2/4, not {part!r}")
    everything = [item.nodeid for item in items]
    mine = set(sorted(everything)[number - 1::count])
    config.hook.pytest_deselected(items=[item for item in items if item.nodeid not in mine])
    items[:] = [item for item in items if item.nodeid in mine]
    if os.environ.get("DD_TEST_LIST"):
        Path(os.environ["DD_TEST_LIST"]).write_text(
            json.dumps({"all": everything, "part": [item.nodeid for item in items]}), encoding="utf-8")
