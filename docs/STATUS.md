# Project status

Last updated: 2026-12-16 (version 0.20.0: security fixes; 0.19.0: first version in this repository).

| Phase | Scope | State | Notes |
|---|---|---|---|
| S1 | Split from Fermi-Data-Platform-Tools (history, build, docs) | done | G1-G4; libfdp 0.20.0 pinned |
| P7 | Qt 6 GUI fdp-qt | done | live listing and MetaCat panel; QtTest suite |
| P8 | SwiftUI app FDP Browser | done | live listing and inspector; XCTests |
| P9 | Packaging | macOS done; Linux, Windows not started | self-contained app, pkg/dmg/zip; notarized builds made up to 0.10.0 |

P-numbers are those of the original plan in the Tools repository.  Changes before
0.19.0 are described in `extern/fdp-tools/docs/STATUS.md`.

0.20.0: FDP Browser acts on the server it displays (#2, G5); macOS installer and
uninstaller no longer trust files an ordinary user may replace (#1, G6).
`fdp-uninstall` moved from `/usr/local/bin` to
`/Library/Application Support/FDP Browser`.  libfdp 0.20.0 (fixes of the second
code review); it needs one new MetaCat login.

0.19.0: no functional change except that fdp-qt reports its own version
(`--version`, About), with the libfdp version next to it in About.  The XCTest
for the app version compares with `VERSION` instead of libfdp's version.

## Open items

1. The Linux and Windows CI jobs cannot read the private submodule until the secret
   `FDP_TOOLS_TOKEN` is set or Fermi-Data-Platform-Tools is public.  The macOS job
   runs on a self-hosted runner (MAC-140784, `~/actions-runner-fdp-gui`); remove
   that runner before this repository is made public.
2. 0.20.0 has not been signed with the Developer ID or notarized; the published
   0.10.0 packages (release of the Tools repository) still have the old installer.
3. Windows has not been built from this repository (`bootstrap.ps1`).
4. Linux packages (RPM/tarball) and a Windows installer.
5. macOS 14 compatibility of the packages needs dependencies built for 14.
