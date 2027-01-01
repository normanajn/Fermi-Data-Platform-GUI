# Fermi Data Platform GUIs

Graphical applications for the [Fermi Data Platform](https://fnal-scd.github.io/fdpdocs/)
(FDP): browse the FDP dCache, transfer files by drag and drop, inspect and
declare MetaCat metadata, and manage tokens.

| Application | Toolkit | Platforms |
|---|---|---|
| **fdp-qt** | Qt 6 Widgets (C++17) | Linux, macOS, Windows 11 |
| **FDP Browser** | SwiftUI | macOS 14+ |

Both use **libfdp** from [Fermi-Data-Platform-Tools](https://github.com/normanajn/Fermi-Data-Platform-Tools) (library, `fdp-*` command-line tools, Python
bindings), pinned here as the git submodule `extern/fdp-tools`.  This repository
also builds the macOS installer packages (app, command-line tools, htgettoken).

![fdp-qt](docs/images/fdp-qt-metadata.png)
![FDP Browser](docs/images/fdp-browser.png)

## Install with pip

```sh
python3 -m pip install Fermi-Data-Platform-GUI    # fdp-qt; Qt 6 from PySide6-Essentials
fdp-qt
```

Linux x86_64/aarch64 and macOS 14+ arm64 (planned first release; see
[PYPI](docs/PYPI.md)).

## Quick start (from source)

```sh
git clone --recurse-submodules git@github.com:normanajn/Fermi-Data-Platform-GUI.git
cd Fermi-Data-Platform-GUI
./bootstrap.sh --install-deps --aqt-qt 6.11.3   # dependencies, private Qt 6 in ~/Qt, build/, tests
./start-fdp-qt.sh --remote /amsc/public         # stop with ./stop-fdp-qt.sh
./start-fdp-browser.sh                          # macOS; stop with ./stop-fdp-browser.sh
scripts/package-macos.sh --build                # macOS: dist/FDP-Browser-*.{pkg,dmg,zip}
```

Windows 11: `powershell -ExecutionPolicy Bypass -File bootstrap.ps1 -InstallDeps`.

Documentation: [INSTALL](docs/INSTALL.md) · [USAGE](docs/USAGE.md) ·
[DESIGN](docs/DESIGN.md) · [DECISIONS](docs/DECISIONS.md) ·
[STATUS](docs/STATUS.md) · [TEST MATRIX](docs/TEST_MATRIX.md) · [PYPI](docs/PYPI.md) · man pages in
`man/` (`man -M man fdp-qt`).  Tokens, roles and configuration keys are
documented in the Tools repository.

## License

BSD 3-Clause, Copyright (c) 2026 Fermi National Accelerator Laboratory; see
[COPYING](COPYING).
