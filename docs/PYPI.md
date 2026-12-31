# The PyPI package

Distribution **Fermi-Data-Platform-GUI**: the program `fdp-qt`, in the PyPI
organization **Fermi-Data-Platform**. Page text: `packaging/pypi/README.md`.
Decisions: G7-G10 in `docs/DECISIONS.md`. FDP Browser (SwiftUI) is not on PyPI;
it is distributed as the macOS packages (`docs/INSTALL.md` section 5).

## Contents

```
site-packages/
  fdp_gui/__init__.py, __main__.py
  fdp_gui/_launcher.py      entry point "fdp-qt": PATH for htgettoken, Qt location
  fdp_gui/bin/fdp-qt        run path ../lib and ../../PySide6/Qt/lib
  fdp_gui/lib/libfdp.*      private copy, built from extern/fdp-tools
  PySide6/Qt/{lib,plugins}  from the dependency PySide6-Essentials
```

| | Linux | macOS |
|---|---|---|
| Wheels | `py3-none-manylinux_2_28_x86_64`; aarch64 built in the manylinux_2_39 image | `py3-none-macosx_14_0_arm64` |
| Qt | PySide6-Essentials 6.8 - 6.x (built against Qt 6.8.3) | same |
| Effective glibc | 2.28 (x86_64), 2.39 (aarch64: PySide6's own wheels) | - |
| libfdp | shared, `fdp_gui/lib` | shared |
| OpenSSL, Boost, yaml-cpp | static (vcpkg) | static (vcpkg) |
| libcurl | static (vcpkg) | system |
| XRootD, OpenMP | no | no |

One wheel per platform serves every Python 3.9+: the program does not use the
Python ABI (`wheel.py-api = "py3"`). Windows: through WSL2 (WSLg), with the Linux
wheels, as for Fermi-Data-Platform-Tools (Tools D65). The Tools CMake stops a
native Windows wheel build.

## Releasing

1. Set `VERSION`, update `docs/STATUS.md` and `docs/TEST_MATRIX.md`, merge to `main`.
2. Optional trial: `git push origin HEAD:testpypi/X.Y.Z`. It is uploaded to TestPyPI
   only.
3. Push the tag: `git tag X.Y.Z && git push origin X.Y.Z`. `.github/workflows/pypi.yml`
   builds the sdist and the three wheels, tests them, uploads to TestPyPI, installs
   from there on three systems, and then waits for approval of the environment
   `pypi`.

A version can be uploaded only once, also to TestPyPI: files of a version that is
already there are skipped, so a changed package needs a new version.

## One-time setup

Trusted Publishing (OIDC), no API token.

1. **PyPI organization.** `Fermi-Data-Platform` exists on pypi.org. On its page
   *Publishing*, add a pending publisher: project `Fermi-Data-Platform-GUI`, owner
   `normanajn`, repository `Fermi-Data-Platform-GUI`, workflow `pypi.yml`,
   environment `pypi`. The first upload creates the project inside the
   organization. (A pending publisher added under the personal account instead
   creates a personal project, which can be transferred to the organization
   afterwards under the project's *Settings*.)
2. **TestPyPI** has separate accounts and organizations. Either create the
   organization there too, or add the pending publisher (environment `testpypi`)
   under the personal account on <https://test.pypi.org/manage/account/publishing/>.
3. **GitHub** repository settings, *Environments*: `testpypi`, and `pypi` with a
   required reviewer.

## Installing from TestPyPI

Dependencies must come from PyPI: names on TestPyPI can belong to anyone.

```sh
python3 -m venv /tmp/fdpgui && . /tmp/fdpgui/bin/activate
pip install "Fermi-Data-Platform-htgettoken>=2.8.0" "PySide6-Essentials>=6.8,<7"
pip install --no-deps --index-url https://test.pypi.org/simple/ Fermi-Data-Platform-GUI
fdp-qt --version
```

## Local build

The wheel builds against a Qt 6.8.3 that is used only for linking
(`packaging/pypi/build-deps.sh`, man page `pypi-build-deps(1)`); a newer Qt from
`bootstrap.sh` (`~/Qt`) would raise the minimum PySide6 version.

macOS (arm64):

```sh
packaging/pypi/build-deps.sh      # ~/fdp-vcpkg (shared with Tools), ~/fdp-qt6
export MACOSX_DEPLOYMENT_TARGET=14.0 CMAKE_TOOLCHAIN_FILE=$HOME/fdp-vcpkg/scripts/buildsystems/vcpkg.cmake
export CMAKE_PREFIX_PATH=$HOME/fdp-qt6
export SKBUILD_CMAKE_DEFINE="FDP_WITH_XROOTD=OFF;FDP_WITH_OPENMP=OFF;VCPKG_TARGET_TRIPLET=arm64-osx-wheel"
python -m build --wheel
delocate-wheel --require-archs arm64 --ignore-missing-dependencies -w wheelhouse dist/*.whl
pip install wheelhouse/*.whl pytest
QT_QPA_PLATFORM=offscreen python packaging/pypi/test_wheel.py
```

Linux, in the manylinux container through cibuildwheel (needs Docker):

```sh
pip install cibuildwheel==4.4.0
python -m cibuildwheel --platform linux --archs native --output-dir wheelhouse
```

## Source distribution

`pip install --no-binary Fermi-Data-Platform-GUI Fermi-Data-Platform-GUI` builds
libfdp (from the sdist's copy of `extern/fdp-tools`) and fdp-qt. Needs a C++17
compiler, CMake 3.20+, Qt 6.2+ development files, libcurl, OpenSSL, Boost 1.75+ and
yaml-cpp. The program then loads PySide6's Qt through its run path. Qt keeps
binary compatibility only from older to newer 6.x, so the system Qt it is built
against must not be newer than the PySide6 that pip installs.
