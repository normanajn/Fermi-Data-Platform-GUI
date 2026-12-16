# Test and compatibility matrix

Results up to 0.18.1 are in `extern/fdp-tools/docs/TEST_MATRIX.md`.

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
