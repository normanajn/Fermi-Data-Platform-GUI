"""Entry point ``fdp-qt`` of the wheel: start the compiled fdp-qt in
``fdp_gui/bin`` with the Qt 6 libraries of PySide6-Essentials.  Not used by
CMake installs or the macOS packages.

The program's run path already names ``../../PySide6/Qt/lib`` (PySide6 in the
same site-packages, the usual case).  When PySide6 lives elsewhere, e.g. in the
system site-packages of a ``--system-site-packages`` environment, its library
directory is put in front of the loader's search path instead.  Qt finds its
plugins relative to the QtCore library it was loaded from.
"""
import importlib.util
import os
import sys
import sysconfig

HERE = os.path.dirname(os.path.abspath(__file__))
EXE = os.path.join(HERE, "bin", "fdp-qt" + (".exe" if os.name == "nt" else ""))
# Where the run path set by CMake (SKBUILD) looks for Qt.
DEFAULT_QT = os.path.normpath(os.path.join(HERE, os.pardir, "PySide6", "Qt"))
# Must stay in step with the dependency in pyproject.toml.
PYSIDE_REQUIREMENT = "PySide6-Essentials>=6.8,<7"


def qt_dir():
    """The Qt directory of the installed PySide6, without importing PySide6
    (which would load shiboken6 into this short-lived process)."""
    spec = importlib.util.find_spec("PySide6")
    if spec is None or not spec.submodule_search_locations:
        return None
    for loc in spec.submodule_search_locations:
        d = os.path.join(loc, "Qt")
        if os.path.isdir(os.path.join(d, "lib")) or os.path.isdir(os.path.join(d, "bin")):
            return os.path.normpath(d)
    return None


def loader_variable(platform=sys.platform):
    if platform == "darwin":
        return "DYLD_FRAMEWORK_PATH"   # Qt libraries are frameworks in PySide6
    if platform.startswith("win"):
        return "PATH"
    return "LD_LIBRARY_PATH"


def _prepend(env, var, path):
    env[var] = os.pathsep.join(p for p in (path, env.get(var, "")) if p)


def _append(env, var, path):
    env[var] = os.pathsep.join(p for p in (env.get(var, ""), path) if p)


def scripts_dirs():
    """Directories that may hold htgettoken (Fermi-Data-Platform-htgettoken):
    the one of this entry script, then the environment's scripts directory."""
    dirs = []
    for d in (os.path.dirname(os.path.abspath(sys.argv[0])) if sys.argv and sys.argv[0] else "",
              sysconfig.get_path("scripts")):
        if d and os.path.isdir(d) and d not in dirs:
            dirs.append(d)
    return dirs


def environment(base=None, qt=None, scripts=None, platform=sys.platform):
    """Environment for fdp-qt.  htgettoken's directory goes to the end of PATH,
    so that one found on PATH first still wins (as in fdptools._cli)."""
    env = dict(os.environ if base is None else base)
    for d in (scripts_dirs() if scripts is None else scripts):
        if d not in env.get("PATH", "").split(os.pathsep):
            _append(env, "PATH", d)
    if qt and os.path.normcase(os.path.normpath(qt)) != os.path.normcase(DEFAULT_QT):
        lib = os.path.join(qt, "bin" if platform.startswith("win") else "lib")
        _prepend(env, loader_variable(platform), lib)
    return env


def main():
    if not os.path.isfile(EXE):
        sys.exit("fdp-qt: %s is missing from this installation of Fermi-Data-Platform-GUI" % EXE)
    qt = qt_dir()
    if qt is None:
        sys.exit("fdp-qt: Qt 6 comes from PySide6-Essentials, which is not installed here:\n"
                 "    %s -m pip install '%s'" % (sys.executable, PYSIDE_REQUIREMENT))
    env = environment(qt=qt)
    argv = [EXE] + sys.argv[1:]
    if os.name == "nt":
        import subprocess
        try:
            sys.exit(subprocess.call(argv, env=env))
        except KeyboardInterrupt:
            sys.exit(130)
    os.execve(EXE, argv, env)


if __name__ == "__main__":
    main()
