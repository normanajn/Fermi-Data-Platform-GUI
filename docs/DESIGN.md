# Design of the FDP GUIs

```
 fdp-qt (Qt 6)          FDP Browser.app (SwiftUI)
      | C++ API                | fdp_c.h C ABI
      +-----------+------------+
          libfdp (extern/fdp-tools, pinned)
```

* The GUIs hold no protocol code: storage, tokens, MetaCat and configuration are
  libfdp's.  Its design is in `extern/fdp-tools/docs/DESIGN.md`.
* The top-level `CMakeLists.txt` adds the submodule with `add_subdirectory` and
  puts libfdp and the tools at the top of `build/`, where the Xcode project
  (`FDP_BUILD_DIR`) and `scripts/package-macos.sh` take them from.
* Versions: `VERSION` is the GUI version (About panels, packages).  libfdp and
  the bundled `fdp-*` tools report the version of the submodule.

## `fdp-qt` (Qt6 Widgets, C++)

* Links libfdp directly.
* Layout: a split view with the local filesystem on the left and a lazily
  loaded FDP tree (PROPFIND per expanded directory) on the right.
* A transfer queue with per-file progress, cancel and retry.
* A metadata panel: the MetaCat record of the selected file, via
  `find_by_path`.
* A MetaCat tab (namespaces → datasets → files, MQL box), a declare dialog
  with AmSC fields prefilled, and a role/token status bar.
* Threading:
  * Work runs as `QRunnable`s in a `QThreadPool`.
  * Results and progress return through queued signals; widgets are never
    touched from a worker.
  * Token logins use headless htgettoken, with the URL delivered through the
    output callback and opened with `QDesktopServices`.
* Tested with QtTest and CppUnit for the models.

## FDP Browser (SwiftUI, macOS 14+)

* Uses libfdp through the C ABI. A module map exposes `fdp_c.h`, and
  `LibFDP.swift` wraps it in Swift types decoded from JSON with `Codable`.
* Progress callbacks are bridged to `AsyncStream`.
* UI: `NavigationSplitView` and `Table`; state uses the Observation framework.
* The Globus refresh token is kept in the Keychain.
* The project is generated with XcodeGen and built with xcodebuild. Signing
  follows `Apple-Develop-Signing-Instructions.md`. Tested with XCTest.
