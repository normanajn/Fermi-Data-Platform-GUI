#!/usr/bin/env bash
# build-deps.sh - what the fdp-qt wheels are built with.  Run by cibuildwheel
# (before-all), see docs/PYPI.md and pypi-build-deps(1).
#
#   1. libfdp's static C++ dependencies from vcpkg: the recipe of the pinned
#      Fermi-Data-Platform-Tools (extern/fdp-tools/packaging/pypi/build-deps.sh).
#   2. Qt $QT_VERSION (qtbase) from aqtinstall, linked against but never shipped:
#      at run time Qt comes from PySide6-Essentials >= the same minor version.
#      Linux: /opt/qt6, macOS: ~/fdp-qt6 (symbolic links; CMAKE_PREFIX_PATH).
#   3. Linux: the system libraries PySide6's Qt needs to run the offscreen
#      platform plugin in the wheel test.
#
# Environment: QT_VERSION (default below), AQT_VERSION.
set -euo pipefail
QT_VERSION="${QT_VERSION:-6.8.3}"     # oldest Qt the wheel supports: pyproject.toml
AQT_VERSION="${AQT_VERSION:-3.3.0}"
here="$(cd "$(dirname "$0")" && pwd)"
top="$(cd "$here/../.." && pwd)"

# The aarch64 image is manylinux_2_39 (AlmaLinux 10), where OpenSSL's Configure
# needs core Perl modules (FindBin, lib, File::Compare ...) that are separate
# packages there: the full "perl" before the Tools recipe builds OpenSSL.
if [ "$(uname -s)" = Linux ]; then
    dnf install -y -q perl
fi
bash "$top/extern/fdp-tools/packaging/pypi/build-deps.sh"

case "$(uname -s)" in
  Linux)
    # Qt6Gui's CMake package needs the OpenGL and xkbcommon headers; the
    # rest is what PySide6's QtGui and the offscreen plugin load at run time.
    dnf install -y -q mesa-libGL-devel mesa-libEGL-devel libxkbcommon-devel \
        fontconfig freetype dbus-libs glib2 gdb   # gdb: test_wheel.py backtraces
    py=/opt/python/cp312-cp312/bin/python
    aqt_venv=/opt/aqt; qt_root=/opt/Qt; link=/opt/qt6
    case "$(uname -m)" in
      x86_64)  host=linux;       arch=linux_gcc_64;    sub=gcc_64 ;;
      aarch64) host=linux_arm64; arch=linux_gcc_arm64; sub=gcc_arm64 ;;
      *) echo "unsupported machine $(uname -m)" >&2; exit 1 ;;
    esac
    archives=(qtbase icu) ;;   # Qt's libraries need its own ICU to link
  Darwin)
    py=python3
    aqt_venv="$HOME/fdp-aqt"; qt_root="$HOME/fdp-qt"; link="$HOME/fdp-qt6"
    host=mac; arch=clang_64; sub=macos
    archives=(qtbase) ;;
  *) echo "unsupported system" >&2; exit 1 ;;
esac

[ -x "$aqt_venv/bin/aqt" ] || { "$py" -m venv "$aqt_venv" && "$aqt_venv/bin/pip" install -q "aqtinstall==$AQT_VERSION"; }
if [ ! -f "$qt_root/$QT_VERSION/$sub/lib/cmake/Qt6/Qt6Config.cmake" ]; then
    "$aqt_venv/bin/aqt" install-qt "$host" desktop "$QT_VERSION" "$arch" \
        --outputdir "$qt_root" --archives "${archives[@]}"
fi
ln -sfn "$qt_root/$QT_VERSION/$sub" "$link"
if [ "$(uname -s)" = Darwin ]; then
    # Qt 6.8 links the AGL framework, which the macOS 26 SDK no longer has
    # (Qt 6.9+ does not).  This Qt is only linked against, so drop that line.
    sed -i '' '/INTERFACE \${__opengl_agl_fw_path}/d' "$link/lib/cmake/Qt6/FindWrapOpenGL.cmake"
fi
echo "build-deps: Qt $QT_VERSION in $link"
