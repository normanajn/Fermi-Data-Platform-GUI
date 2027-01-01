"""Checks of an installed Fermi-Data-Platform-GUI wheel: run by cibuildwheel
and after a (Test)PyPI upload (docs/PYPI.md).

    QT_QPA_PLATFORM=offscreen python packaging/pypi/test_wheel.py

Starts fdp-qt as a user would (entry script, environment not activated), with
Qt from PySide6-Essentials, and checks that nothing in the wheel points at the
build machine.  The window test needs no network: the listing may fail, the
screenshot is taken after a fixed delay either way.
"""
import importlib.metadata as md
import os
import re
import subprocess
import sys
import sysconfig
import tempfile

DIST = "Fermi-Data-Platform-GUI"
scripts = sysconfig.get_path("scripts")
ext = ".exe" if os.name == "nt" else ""
# As a user without an activated environment: the scripts are not on PATH.
env = {k: v for k, v in os.environ.items() if not k.startswith(("FDP_", "BEARER_TOKEN")) and k != "VIRTUAL_ENV"}
env["PATH"] = os.pathsep.join(p for p in env.get("PATH", "").split(os.pathsep)
                              if os.path.normcase(os.path.abspath(p)) != os.path.normcase(os.path.abspath(scripts)))
env["FDP_CONFIG"] = env["FDP_ENV_FILE"] = os.devnull
env.setdefault("QT_QPA_PLATFORM", "offscreen")


def run(*cmd, timeout=120):
    return subprocess.run([os.path.join(scripts, cmd[0] + ext), *cmd[1:]], env=env,
                          capture_output=True, text=True, timeout=timeout)


version = md.version(DIST)
print(DIST, version, "on Python", sys.version.split()[0], sysconfig.get_platform())

# dependencies: our htgettoken (not the distribution called "htgettoken") and PySide6's Qt
reqs = sorted(r for r in md.requires(DIST) if "extra" not in r)
assert reqs == ["Fermi-Data-Platform-htgettoken>=2.8.0", "PySide6-Essentials<7,>=6.8"], reqs
try:
    other = md.version("htgettoken")
except md.PackageNotFoundError:
    other = None
assert other is None, "the upstream htgettoken distribution got installed as well"
print("  htgettoken:", md.version("Fermi-Data-Platform-htgettoken"),
      " PySide6-Essentials:", md.version("PySide6-Essentials"))
subprocess.run([sys.executable, "-m", "pip", "check"], check=False)

import fdp_gui  # noqa: E402
from fdp_gui import _launcher  # noqa: E402

assert fdp_gui.__version__ == version, (fdp_gui.__version__, version)
assert os.path.isfile(_launcher.EXE), _launcher.EXE
qt = _launcher.qt_dir()
assert qt, "PySide6's Qt directory not found"
print("  fdp-qt:", _launcher.EXE)
print("  Qt:", qt, "(default location)" if os.path.normcase(qt) == os.path.normcase(_launcher.DEFAULT_QT) else "")
launch_env = _launcher.environment(base=env, qt=qt, scripts=[scripts])
assert any(os.path.isfile(os.path.join(d, "htgettoken" + ext)) for d in launch_env["PATH"].split(os.pathsep)), \
    "htgettoken is not on fdp-qt's PATH"

# Linkage: libfdp from the wheel, Qt from PySide6, nothing from the build machine.
if sys.platform == "darwin":
    out = subprocess.run(["otool", "-L", _launcher.EXE], capture_output=True, text=True, check=True).stdout
    deps = [ln.split()[0] for ln in out.splitlines()[1:] if ln.strip()]
    loads = subprocess.run(["otool", "-l", _launcher.EXE], capture_output=True, text=True, check=True).stdout
    rpaths = re.findall(r"cmd LC_RPATH\s+cmdsize \d+\s+path (\S+)", loads)
    assert rpaths == ["@loader_path/../lib", "@loader_path/../../PySide6/Qt/lib"], rpaths
    for d in deps:
        assert d.startswith(("/usr/lib/", "/System/Library/", "@rpath/", "@loader_path/../lib/")), \
            "dependency outside the system and the wheel: " + d
    # delocate-wheel rewrites @rpath/libfdp.dylib to the path inside the wheel
    assert {"@rpath/libfdp.dylib", "@loader_path/../lib/libfdp.dylib"} & set(deps), deps
    assert any(d.startswith("@rpath/QtWidgets.framework/") for d in deps), deps
elif sys.platform.startswith("linux"):
    out = subprocess.run(["readelf", "-d", _launcher.EXE], capture_output=True, text=True, check=True).stdout
    runpath = re.search(r"\((?:RUNPATH|RPATH)\)\s+Library r(?:un)?path: \[([^\]]*)\]", out)
    assert runpath, out
    for p in runpath.group(1).split(":"):
        assert p.startswith("$ORIGIN"), "build path in the run path: " + runpath.group(1)
    needed = re.findall(r"\(NEEDED\)\s+Shared library: \[([^\]]+)\]", out)
    gl = [n for n in needed if re.match(r"lib(GL|GLX|OpenGL|EGL|GLdispatch)\b", n)]
    assert not gl, "fdp-qt links OpenGL (auditwheel would copy glvnd into the wheel): %s" % gl
    # Nothing grafted by auditwheel: libfdp's dependencies are static, Qt is PySide6's.
    site = os.path.dirname(os.path.dirname(os.path.abspath(fdp_gui.__file__)))
    grafted = [d for d in os.listdir(site) if d.lower().startswith("fermi_data_platform_gui") and d.endswith(".libs")]
    assert not grafted, "libraries copied into the wheel by auditwheel: %s" % os.listdir(os.path.join(site, grafted[0]))
    ldd_env = dict(env)
    ldd_env.update({k: v for k, v in launch_env.items() if k == "LD_LIBRARY_PATH"})
    out = subprocess.run(["ldd", _launcher.EXE], env=ldd_env, capture_output=True, text=True, check=True).stdout
    assert "not found" not in out, out
    libs = dict(re.findall(r"^\s*(\S+) => (\S+)", out, re.M))
    for name, path in libs.items():
        if name.startswith("libQt6"):
            assert os.path.realpath(path).startswith(os.path.realpath(qt)), (name, path)
    assert os.path.realpath(libs["libfdp.so"]).startswith(os.path.realpath(os.path.dirname(fdp_gui.__file__))), libs
print("  linkage ok")



def diagnose(r, args):
    """After a crash: the same command under gdb (Linux, if installed) and with
    QT_DEBUG_PLUGINS, so the CI log shows where it happened."""
    if r.returncode >= 0:
        return
    print("  fdp-qt died with signal %d; diagnostics:" % -r.returncode)
    import shutil
    if sys.platform.startswith("linux") and shutil.which("gdb"):
        g = subprocess.run(["gdb", "-batch", "-nx", "-ex", "run", "-ex", "bt 40", "-ex", "info sharedlibrary",
                            "--args", _launcher.EXE] + list(args), env=launch_env,
                           capture_output=True, text=True, timeout=300)
        print(g.stdout[-20000:], g.stderr[-4000:])
    d = dict(launch_env, QT_DEBUG_PLUGINS="1")
    q = subprocess.run([_launcher.EXE] + list(args), env=d, capture_output=True, text=True, timeout=120)
    print(q.stderr[-8000:])


launch_env = _launcher.environment(base=env, qt=qt)
r = run("fdp-qt", "--version")
diagnose(r, ["--version"])
assert r.returncode == 0 and r.stdout.split() == ["fdp-qt", version], (r.returncode, r.stdout, r.stderr)
print("  fdp-qt --version:", r.stdout.strip())

with tempfile.TemporaryDirectory() as tmp:
    png = os.path.join(tmp, "fdp-qt.png")
    r = run("fdp-qt", "--screenshot", png, "--screenshot-delay", "1500", "--local", tmp,
            "--set", "endpoints.webdav=https://127.0.0.1:9/", timeout=180)
    assert r.returncode == 0, (r.returncode, r.stdout, r.stderr)
    with open(png, "rb") as f:
        head = f.read(24)
    assert head[:8] == b"\x89PNG\r\n\x1a\n", head
    w, h = int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
    assert w >= 400 and h >= 300, (w, h)
    print("  main window ok (%dx%d, platform %s)" % (w, h, env["QT_QPA_PLATFORM"]))

tests = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tests", "test_launcher.py")
if os.path.isfile(tests):
    sys.exit(subprocess.call([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", tests]))
