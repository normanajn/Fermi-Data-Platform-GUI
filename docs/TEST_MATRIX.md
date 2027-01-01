# Test and compatibility matrix

Results up to 0.18.1 are in `extern/fdp-tools/docs/TEST_MATRIX.md`.

## 0.21.0: PyPI distribution (2026-12-31)

| Check | Result |
|---|---|
| Merged: #10 (PyPI), #8 (Windows `fdp-qt-tests`), #9 (`bootstrap.sh` apt list); no conflicts | - |
| PR #8 CI: linux, macos, windows | pass |
| Wheels and TestPyPI install test: see the PyPI section below (TestPyPI 0.20.1 is the trial; 0.21.0 is tested again by the tag run) | pass |
| `ci` on `main` after the merges, and the 0.21.0 tag run | CI |

## PyPI packaging, branch feature/pypi (2026-12-31, macOS 26 arm64)

| Check | Result |
|---|---|
| `python -m build --wheel` (scikit-build-core, Qt 6.8.3 from aqt, vcpkg arm64-osx-wheel): `py3-none-macosx_14_0_arm64`, 3.2 MB (fdp-qt + libfdp) | pass, after removing AGL from Qt 6.8's FindWrapOpenGL (G9) |
| `delocate-wheel`: libfdp rewritten to `@loader_path/../lib`, Qt `@rpath` references left for PySide6 | pass |
| `twine check --strict` wheel and sdist | pass |
| `test_wheel.py` in a clean venv (Python 3.12) with PySide6-Essentials **6.12.1**: dependencies, linkage, `--version`, main window offscreen 1400x900, launcher tests | pass |
| same with PySide6-Essentials **6.8.3** (lowest allowed) | pass |
| Qt platform plugins found in `PySide6/Qt/plugins` without `QT_PLUGIN_PATH` (`QT_DEBUG_PLUGINS`) | pass |
| Normal CMake build with Qt 6.11.3: ctest 3/3 (QtTest, installer, `wheel-launcher-tests`); `.app` bundle and install layout unchanged | pass |
| cibuildwheel Linux aarch64 in Docker | **not run**: dnf in the container rejects the intercepted TLS certificate of the AlmaLinux mirror |
| CI PR #10 run 1: sdist (incl. build on Ubuntu), macOS wheel, ci linux/macos | pass |
| CI PR #10 run 1: aarch64 wheel in manylinux_2_28 | **fail**: aqt arm64 Qt `moc` needs GLIBC_2.38; moved to manylinux_2_39 |
| CI PR #10 run 2-3: x86_64 wheel built, linkage ok, `fdp-qt --version` **SIGSEGV** with PySide6 6.9.3; gdb: `__glDispatchInit` in the libGLdispatch auditwheel grafted (fdp-qt linked libOpenGL/libGLX through Qt6::Gui) | fixed: no GL link; test asserts no GL NEEDED and nothing grafted |
| CI PR #10 run 3: aarch64 in manylinux_2_39, vcpkg OpenSSL Configure failed (Perl modules) | fixed: full `perl` |
| CI PR #10 (492de3e): wheels linux-x86_64, linux-aarch64 (manylinux_2_39), macos-arm64 with test_wheel.py; test-aarch64 on Ubuntu 24.04; sdist | pass |
| TestPyPI 0.20.1: upload; install with `--no-deps --only-binary` + PyPI deps and test_wheel.py on ubuntu-24.04, ubuntu-24.04-arm, macos-15 | pass |
| `ci` windows: `fdp-qt-tests` fails as on `main` (STATUS open item 1); `wheel-launcher-tests` passes | pre-existing |
| fdp-qt from the wheel on a real display (cocoa, xcb/wayland) and a token login | **not run** |

## 0.20.1: libfdp 0.20.2 (2026-12-17, macOS 26 arm64)

| Check | Result |
|---|---|
| `./bootstrap.sh`: ctest 2/2 (QtTest, installer scripts); venv with Fermi-Data-Platform-htgettoken 2.8.0 | pass |
| XCTest 25/25 | pass |
| Linux, Windows | CI |

## 0.20.0: security fixes (2026-12-16, macOS 26 arm64)

| Check | Result |
|---|---|
| `tests/test_installer.py` (5; ctest `macos-installer-tests`): forged manifest, directory and file links below `/usr/local`, tools installed by hand, install/upgrade/uninstall in a scratch volume; on the old scripts 4 failed, 2 of them only for lack of the new script layout | pass |
| `EndpointTests` with two mock servers: delete, download, upload, new folder, open, up, back, refresh, Copy URL, declare; the configured server gets no request. The first 5 tests all failed on the old code | pass (XCTest 25/25) |
| fdp-qt with libfdp 0.20.0: QtTest | pass |
| `package-macos.sh --build --formats pkg` (ad-hoc): uninstaller root-owned with the built-in list; its postinstall run on a scratch volume; `fdp-uninstall --dry-run` on a Mac with an older version | pass |
| Installation with `installer` and a real `fdp-uninstall` (root), including removal of the application and `--purge` | **not run** |
| Developer ID signing, notarization | not run |

## 0.19.0: split (2026-12-16)

| Check | macOS 26 arm64 (AppleClang, Qt 6.11.3 aqt) | Ubuntu 24.04 arm64 container |
|---|---|---|
| libfdp, `fdp-*` and fdp-qt from the submodule | pass, XRootD on | pass, XRootD off |
| QtTest (`ctest`), including the mock dCache of the submodule | pass | pass |
| Installed fdp-qt finds the installed libfdp | pass | pass |
| FDP Browser XCTest | 15/15 pass | n/a |
| fdp-qt offscreen, live listing of `/amsc/public` | pass | not run |
| `scripts/package-macos.sh --build`, ad-hoc signed; pkg holds CLI man pages, completion, `fdp.yaml` | pass | n/a |
| Extracted files identical to the Tools repository at 0.18.1 (90 files) | pass | n/a |

Not run: Windows 11; Developer ID signing and notarization; `bootstrap.sh` on
Linux (pip could not verify PyPI's certificate in the container, so CMake was run
directly); manual use of the GUIs.
