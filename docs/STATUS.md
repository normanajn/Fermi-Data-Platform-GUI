# Project status

Last updated: 2026-12-31 (PyPI packaging in progress; version 0.20.1: libfdp 0.20.2; 0.20.0: security fixes; 0.19.0: first version in this repository).

| Phase | Scope | State | Notes |
|---|---|---|---|
| S1 | Split from Fermi-Data-Platform-Tools (history, build, docs) | done | G1-G4; libfdp 0.20.2 pinned |
| P7 | Qt 6 GUI fdp-qt | done | live listing and MetaCat panel; QtTest suite |
| P8 | SwiftUI app FDP Browser | done | live listing and inspector; XCTests |
| P9 | Packaging | macOS done; Linux, Windows not started | self-contained app, pkg/dmg/zip; notarized builds made up to 0.10.0 |
| P10 | PyPI distribution `Fermi-Data-Platform-GUI` (fdp-qt) in the PyPI organization Fermi-Data-Platform | in progress (branch `feature/pypi`) | G7-G10, `docs/PYPI.md`; macOS wheel built and tested locally; Linux wheels in CI only; publisher not yet registered |

P-numbers are those of the original plan in the Tools repository.  Changes before
0.19.0 are described in `extern/fdp-tools/docs/STATUS.md`.

0.20.1: libfdp 0.20.2: fdp-qt reaches the FDP storage from Ubuntu (root CA, Tools
D66).  The macOS packages contain Fermi-Data-Platform-htgettoken (2.8.0) instead of
the upstream htgettoken 2.2.

0.20.0: FDP Browser acts on the server it displays (#2, G5); macOS installer and
uninstaller no longer trust files an ordinary user may replace (#1, G6).
`fdp-uninstall` moved from `/usr/local/bin` to
`/Library/Application Support/FDP Browser`.  libfdp 0.20.0 (fixes of the second
code review); it needs one new MetaCat login.

0.19.0: no functional change except that fdp-qt reports its own version
(`--version`, About), with the libfdp version next to it in About.  The XCTest
for the app version compares with `VERSION` instead of libfdp's version.

## PyPI (P10) steps

| Step | State |
|---|---|
| `pyproject.toml` (scikit-build-core), `fdp_gui` launcher, CMake wheel layout | done |
| `packaging/pypi`: build-deps.sh, test_wheel.py, page README; man pages | done |
| macOS arm64 wheel: build, delocate, twine, install and test_wheel.py with PySide6 6.8.3 and 6.12.1 | done (local) |
| sdist: build, twine check | done (local); build from sdist on Ubuntu: CI |
| Linux x86_64 wheel (cibuildwheel, manylinux_2_28) | CI, PR #10 |
| Linux aarch64 wheel | first CI run failed: aqt's arm64 Qt needs glibc 2.38 in the manylinux_2_28 container; moved to manylinux_2_39 (G9) |
| `.github/workflows/pypi.yml` | green on PR #10 (run for 492de3e) |
| Pending publisher in the PyPI organization Fermi-Data-Platform; TestPyPI; GitHub environments `testpypi`, `pypi` (reviewer, tags only) | done (user, 2026-12-31) |
| TestPyPI trial `testpypi/0.20.1` (492de3e): sdist + 3 wheels uploaded, installed and tested on ubuntu-24.04, ubuntu-24.04-arm, macos-15 | done (2026-12-31) |
| Merge PR #10, tag `X.Y.Z`, approve environment `pypi` | open |
| Move Fermi-Data-Platform-Tools and -htgettoken into the organization | user decision (both are personal projects today) |

## Open items

1. Windows has not been built from this repository (`bootstrap.ps1`).
2. Linux packages (RPM/tarball) and a Windows installer.
3. macOS 14 compatibility of the packages needs dependencies built for 14.
