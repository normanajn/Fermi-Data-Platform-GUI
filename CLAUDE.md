# CLAUDE.md - Fermi Data Platform GUIs

## 1. Project Overview

GUIs for the Fermi Data Platform (FDP): **fdp-qt** (Qt 6 Widgets; Linux, macOS,
Windows) and **FDP Browser** (SwiftUI, macOS 14+), plus the macOS pkg/dmg/zip
packages.  All storage, token and MetaCat work is done by libfdp from
`normanajn/Fermi-Data-Platform-Tools`, pinned as the submodule `extern/fdp-tools`.
Status: `docs/STATUS.md`; decisions: `docs/DECISIONS.md`.

## 2. Setup and Running

```sh
git submodule update --init
./bootstrap.sh --install-deps --aqt-qt 6.11.3     # deps, venv/, private Qt 6 in ~/Qt, build/, ctest
./start-fdp-qt.sh  /  ./stop-fdp-qt.sh
./start-fdp-browser.sh  /  ./stop-fdp-browser.sh  # macOS
scripts/package-macos.sh --build                  # dist/FDP-Browser-*.{pkg,dmg,zip}; FDP_SIGN_IDENTITY etc. to sign
```

Windows 11: `powershell -ExecutionPolicy Bypass -File bootstrap.ps1 -InstallDeps`.

## 3. Architecture

- `CMakeLists.txt` adds `extern/fdp-tools` (override: `FDP_TOOLS_DIR`); libfdp and
  the `fdp-*` tools land at the top of `build/`.
- `src/cpp/qt`: fdp-qt.  Work runs in `Job` (QRunnable) objects; widgets change only
  from queued signals.
- `src/swift`: XcodeGen project (edit `project.yml`, then `xcodegen generate`);
  libfdp through the C ABI; `Task.detached` + `MainActor`.
- Both set htgettoken to `--headless` and show the device URL.
- A remote location in FDP Browser is `FDPEntry.location` / `RemoteAddress.text` (a URL on
  another server than the configured one), never `FDPEntry.path` (G5).
- `packaging/macos`: scripts run as root; never act on anything read from `/usr/local` (G6).
- Library changes go into the Tools repository first (own PR), then move the pin.
- `VERSION` is the GUI version; libfdp reports its own.

## 4. Configuration Schema

Same file and precedence as the tools: `extern/fdp-tools/CLAUDE.md` section 4.
`config/fdp.yaml` is a symlink to the submodule's copy.

## 5. Testing

```sh
ctest --test-dir build --output-on-failure        # QtTest (offscreen, mock dCache); macOS: installer scripts
cd src/swift && xcodegen generate && xcodebuild -project FDPBrowser.xcodeproj -scheme FDPBrowser \
    -derivedDataPath ../../build/xcode FDP_BUILD_DIR=$PWD/../../build test
```
