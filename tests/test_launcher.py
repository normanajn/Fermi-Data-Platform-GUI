#!/usr/bin/env python3
"""Tests of the wheel's entry point fdp_gui._launcher (environment for fdp-qt).
Need no build and no PySide6:

    python3 -m pytest tests/test_launcher.py     # also run by ctest
    python3 tests/test_launcher.py               # without pytest
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try:   # the installed package when run by test_wheel.py, else the source tree
    from fdp_gui import _launcher as L
except ImportError:
    sys.path.insert(0, os.path.join(ROOT, "src"))
    from fdp_gui import _launcher as L

SEP = os.pathsep


def test_htgettoken_dir_goes_last_on_path():
    env = L.environment(base={"PATH": SEP.join(["/usr/bin", "/bin"])}, qt=None, scripts=["/venv/bin"])
    assert env["PATH"].split(SEP) == ["/usr/bin", "/bin", "/venv/bin"]


def test_path_entry_not_repeated():
    env = L.environment(base={"PATH": SEP.join(["/venv/bin", "/usr/bin"])}, qt=None, scripts=["/venv/bin"])
    assert env["PATH"].split(SEP) == ["/venv/bin", "/usr/bin"]


def test_empty_path():
    env = L.environment(base={}, qt=None, scripts=["/venv/bin"])
    assert env["PATH"] == "/venv/bin"


def test_default_qt_needs_no_loader_variable():
    for plat in ("linux", "darwin"):
        env = L.environment(base={"PATH": "/usr/bin"}, qt=L.DEFAULT_QT, scripts=[], platform=plat)
        assert L.loader_variable(plat) not in env, plat


def test_other_qt_goes_first_on_loader_path():
    qt = os.path.join(os.sep, "elsewhere", "PySide6", "Qt")
    env = L.environment(base={"PATH": "/usr/bin", "LD_LIBRARY_PATH": "/opt/lib"}, qt=qt, scripts=[],
                        platform="linux")
    assert env["LD_LIBRARY_PATH"].split(SEP) == [os.path.join(qt, "lib"), "/opt/lib"]
    env = L.environment(base={"PATH": "/usr/bin"}, qt=qt, scripts=[], platform="darwin")
    assert env["DYLD_FRAMEWORK_PATH"] == os.path.join(qt, "lib")


def test_windows_qt_bin_on_path():
    qt = os.path.join(os.sep, "elsewhere", "PySide6", "Qt")
    env = L.environment(base={"PATH": "/usr/bin"}, qt=qt, scripts=[], platform="win32")
    assert env["PATH"].split(SEP)[0] == os.path.join(qt, "bin")


def test_base_not_modified():
    base = {"PATH": "/usr/bin"}
    L.environment(base=base, qt="/x/PySide6/Qt", scripts=["/venv/bin"], platform="linux")
    assert base == {"PATH": "/usr/bin"}


def test_requirement_matches_pyproject():
    pyproject = os.path.join(ROOT, "pyproject.toml")
    if not os.path.isfile(pyproject):   # installed copy without the source tree
        return
    with open(pyproject) as f:
        assert '"%s"' % L.PYSIDE_REQUIREMENT in f.read()


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    for name, f in tests:
        f()
        print("ok", name)
    print("%d tests passed" % len(tests))
