# Installing, building and running the FDP GUIs

All commands run from the repository root unless noted.

## 0. With pip (fdp-qt only)

```sh
python3 -m venv ~/fdp-gui && ~/fdp-gui/bin/pip install Fermi-Data-Platform-GUI
~/fdp-gui/bin/fdp-qt                     # or: pipx install Fermi-Data-Platform-GUI
```

The wheel contains fdp-qt and its own libfdp; Qt 6 comes from the dependency
PySide6-Essentials and htgettoken from Fermi-Data-Platform-htgettoken.  The
extra `[tools]` adds the `fdp-*` commands.  Platforms, building the wheels and
releasing: `docs/PYPI.md`.

## 1. Source and dependencies

```sh
git clone --recurse-submodules git@github.com:normanajn/Fermi-Data-Platform-GUI.git
git submodule update --init            # in a clone made without --recurse-submodules
```

`extern/fdp-tools` is [Fermi-Data-Platform-Tools](https://github.com/normanajn/Fermi-Data-Platform-Tools) at a pinned commit.  CMake builds libfdp and
the `fdp-*` tools from it into the top of `build/`.  Its dependencies (libcurl,
OpenSSL, Boost 1.75+, yaml-cpp, optionally XRootD and OpenMP) are described in
its `docs/INSTALL.md`; `./bootstrap.sh --install-deps` installs them with Qt 6
(brew, dnf or apt).  `./bootstrap.sh --help` lists the options; see also
`man -M man bootstrap`.

To work on both repositories at once, build against another checkout:

```sh
CMAKE_ARGS="-DFDP_TOOLS_DIR=$PWD/../Fermi-Data-Platform-Tools" ./bootstrap.sh --build-dir build-dev
```

(FDP Browser then also needs `FDP_TOOLS_DIR=...` on the `xcodebuild` command line.)

To move the pin to a newer libfdp:

```sh
git -C extern/fdp-tools fetch --tags && git -C extern/fdp-tools checkout 0.19.0
./bootstrap.sh && git add extern/fdp-tools && git commit -m "libfdp 0.19.0"
```

## 2. Qt 6 for fdp-qt

Homebrew's `qtbase` refuses to install while `qt@5` is linked (both provide
`qmake` and friends). To avoid unlinking `qt@5`, install a private Qt 6 into
`~/Qt` with aqtinstall. This touches no system packages:

```sh
./bootstrap.sh --aqt-qt 6.11.3                       # downloads ~/Qt/6.11.3/macos, builds with Qt
./bootstrap.sh --qt-prefix ~/Qt/6.11.3/macos         # reuse an existing Qt
brew install qtbase && ./bootstrap.sh                # if qt@5 is not linked
```

Without a prefix, bootstrap uses Homebrew `qtbase` if present, else the newest
`~/Qt/6.*/macos`.

On Linux `--aqt-qt` installs `~/Qt/VERSION/gcc_64`.

## 3. Windows 11

From a "Developer PowerShell for VS 2022"; vcpkg supplies the libraries and
builds `qtbase` from source, which takes a while the first time:

```powershell
powershell -ExecutionPolicy Bypass -File bootstrap.ps1 -InstallDeps
```

Parameters: `-InstallDeps -Debug -NoBuild -NoTests -BuildDir DIR -Vcpkg DIR -HtgettokenSrc DIR`.

## 4. CMake options

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH=$HOME/Qt/6.11.3/macos
cmake --build build -j 8
cmake --install build --prefix $HOME/.local     # fdp-qt, libfdp, the fdp-* tools, man pages
```

| option | default | meaning |
|---|---|---|
| `FDP_GUI_BUILD_QT` | ON | `fdp-qt`; OFF builds only what FDP Browser needs |
| `FDP_GUI_BUILD_TESTS` | ON | QtTest suite (ctest) |
| `FDP_TOOLS_DIR` | `extern/fdp-tools` | Fermi-Data-Platform-Tools source tree |
| `FDP_BUILD_CLI`, `FDP_WITH_XROOTD`, `FDP_WITH_OPENMP` | ON | passed to libfdp's build |
| `CMAKE_OSX_DEPLOYMENT_TARGET` | 14.0 | minimum macOS |

## 5. FDP Browser (macOS app)

```sh
./start-fdp-browser.sh                        # builds libfdp, generates the project, builds and opens the app
```

Manual build:

```sh
cmake --build build --target fdp
cd src/swift
xcodegen generate
xcodebuild -project FDPBrowser.xcodeproj -scheme FDPBrowser -configuration Release \
           -derivedDataPath ../../build/xcode FDP_BUILD_DIR=$PWD/../../build build
open "../../build/xcode/Build/Products/Release/FDP Browser.app" --args --path /amsc/public
```

Stop it with `./stop-fdp-browser.sh`.

In Xcode: configure the CMake tree once (`./bootstrap.sh --no-qt`),
then `open src/swift/FDPBrowser.xcodeproj`, scheme **FDPBrowser**, ⌘R / ⌘U.  The
pre-build phase *Build libfdp (CMake)* runs `cmake --build $FDP_BUILD_DIR --target fdp`
(default `build/`) in a clean environment before every build, so C++ changes are
picked up (about 1 s when nothing changed).  `FDP_SKIP_CMAKE=YES` (build setting
or `xcodebuild ... FDP_SKIP_CMAKE=YES`) skips it.  The project is generated from
`src/swift/project.yml`: make changes there and rerun `xcodegen generate`, as
settings edited in the Xcode GUI are overwritten.

### macOS packages (installer, disk image, zip)

The build above links Homebrew libraries in place and runs only on the build
machine.  `scripts/package-macos.sh` (man `package-macos(1)`) makes a
self-contained bundle and packages it:

```sh
scripts/package-macos.sh --build              # ad-hoc signed, for this Mac / testing
ls dist/   # FDP-Browser-0.19.0-macos-arm64.{pkg,dmg,zip}, SHA256SUMS
```

What goes into `FDP Browser.app`:

| Path | Content |
|---|---|
| `Contents/MacOS/FDP Browser` | the SwiftUI app |
| `Contents/Helpers/fdp-*` | the `fdp-*` command-line tools |
| `Contents/Helpers/htgettoken` | PyInstaller one-file htgettoken (from `venv/`); used when none is on `PATH` |
| `Contents/Frameworks/` | libfdp, OpenSSL, Boost, yaml-cpp, XrdCl, libomp and the XRootD security plugins (`libXrdSec-6.so`, `libXrdSecztn-6.so`, …), rewritten to `@rpath` by `scripts/bundle-dylibs.py` |

The installer package has two choices: the application (`/Applications`) and
the command-line tools (`/usr/local/bin/fdp-*` symlinks into the app,
man pages, completion, `/usr/local/share/fdp/fdp.yaml`).  `fdp-uninstall` is in
`/Library/Application Support/FDP Browser`, where only root can change it:

```sh
sudo installer -pkg dist/FDP-Browser-0.19.0-macos-arm64.pkg -target /    # or double-click it
fdp-diag                                      # htgettoken: /Applications/FDP Browser.app/Contents/Helpers/htgettoken
# removes app, links, man pages, receipts (--purge: also ~/.config/fdp)
sudo "/Library/Application Support/FDP Browser/fdp-uninstall"
```

The disk image is the drag-to-Applications alternative (app only).

**Minimum macOS.**  The bundle needs the highest minimum macOS of the
libraries in it.  Homebrew bottles are built for the host OS, so a package
built on macOS 26 with Homebrew requires macOS 26 (the script sets
`LSMinimumSystemVersion` and the installer's OS check accordingly) and runs
on the architecture of the build (arm64).  For older systems build the
dependencies with `MACOSX_DEPLOYMENT_TARGET=14.0` (e.g. vcpkg or source
builds) and point CMake at them.

**Signing and notarization.**  For distribution to other Macs use the
Developer ID identities and a notarytool profile:

```sh
xcrun notarytool store-credentials fdp-notary --apple-id anorman@fnal.gov --team-id H7PRZ8RA2Z   # once
FDP_SIGN_IDENTITY="Developer ID Application: Andrew Norman (H7PRZ8RA2Z)" \
FDP_INSTALLER_IDENTITY="Developer ID Installer: Andrew Norman (H7PRZ8RA2Z)" \
FDP_NOTARY_PROFILE=fdp-notary scripts/package-macos.sh --build
spctl --assess --type install -v dist/FDP-Browser-0.19.0-macos-arm64.pkg   # accepted, source=Notarized Developer ID
```

Every Mach-O file is signed with the hardened runtime and a timestamp; the
htgettoken helper additionally gets `disable-library-validation`
(`packaging/macos/htgettoken.entitlements`) because PyInstaller's bootloader
loads the Python runtime it unpacks.  An ad-hoc build opened on another Mac
is blocked by Gatekeeper; allow it in System Settings > Privacy & Security >
"Open Anyway", or `xattr -dr com.apple.quarantine "/Applications/FDP Browser.app"`.

## 6. Tests

```sh
ctest --test-dir build --output-on-failure      # QtTest, offscreen, against the mock dCache
cd src/swift && xcodebuild -project FDPBrowser.xcodeproj -scheme FDPBrowser \
    -derivedDataPath ../../build/xcode FDP_BUILD_DIR=$PWD/../../build test
```

libfdp, CLI and Python tests run in Fermi-Data-Platform-Tools.

The wheel's entry point has its own tests (`tests/test_launcher.py`, ctest
`wheel-launcher-tests`, no PySide6 needed); an installed wheel is checked with
`QT_QPA_PLATFORM=offscreen python packaging/pypi/test_wheel.py`
(`pypi-test-wheel(1)`).
