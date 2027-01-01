cmake_minimum_required(VERSION 3.20)

# Fermi Data Platform GUIs: fdp-qt (Qt 6) here, FDP Browser (SwiftUI) in
# src/swift with Xcode.  libfdp and the fdp-* tools are built from the pinned
# submodule extern/fdp-tools (Fermi-Data-Platform-Tools).
file(STRINGS "${CMAKE_CURRENT_SOURCE_DIR}/VERSION" FDP_GUI_VERSION LIMIT_COUNT 1)
set(CMAKE_OSX_DEPLOYMENT_TARGET "14.0" CACHE STRING "Minimum macOS version")
project(fermi-data-platform-gui VERSION ${FDP_GUI_VERSION} LANGUAGES C CXX)

include(GNUInstallDirs)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
    set(CMAKE_BUILD_TYPE RelWithDebInfo CACHE STRING "Build type" FORCE)
endif()

option(FDP_GUI_BUILD_QT "Build the fdp-qt Qt 6 GUI (OFF: libfdp and the tools only, e.g. for FDP Browser)" ON)
option(FDP_GUI_BUILD_TESTS "Build the QtTest suite" ON)
set(FDP_TOOLS_DIR "${CMAKE_CURRENT_SOURCE_DIR}/extern/fdp-tools" CACHE PATH
    "Fermi-Data-Platform-Tools source tree (default: the submodule)")
if(NOT EXISTS "${FDP_TOOLS_DIR}/CMakeLists.txt")
    message(FATAL_ERROR "${FDP_TOOLS_DIR} has no Fermi-Data-Platform-Tools source; run: git submodule update --init")
endif()

if(WIN32)
    # Executables next to fdp.dll; windows.h must not define min/max.
    set(CMAKE_RUNTIME_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR})
    add_compile_definitions(NOMINMAX WIN32_LEAN_AND_MEAN)
endif()

# ---------------------------------------------------------------- libfdp, fdp-*
# libfdp and the tools go to the top of the build tree, where the Xcode
# project and scripts/package-macos.sh look for them.
set(FDP_SHARED ON CACHE BOOL "FDP Browser and fdp-qt load libfdp as a shared library" FORCE)
set(FDP_BUILD_TESTS OFF CACHE BOOL "Core tests run in Fermi-Data-Platform-Tools")
foreach(_kind LIBRARY RUNTIME)
    set(_saved_${_kind} "${CMAKE_${_kind}_OUTPUT_DIRECTORY}")
    set(CMAKE_${_kind}_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR})
endforeach()
add_subdirectory("${FDP_TOOLS_DIR}" fdp-tools)
foreach(_kind LIBRARY RUNTIME)
    set(CMAKE_${_kind}_OUTPUT_DIRECTORY "${_saved_${_kind}}")
endforeach()

# Installed executables find libfdp in ../lib.
if(APPLE)
    set(CMAKE_INSTALL_RPATH "@loader_path/../${CMAKE_INSTALL_LIBDIR}")
elseif(UNIX)
    set(CMAKE_INSTALL_RPATH "$ORIGIN/../${CMAKE_INSTALL_LIBDIR}")
endif()

# A wheel (scikit-build-core sets SKBUILD) carries COPYING in its .dist-info
# (pyproject.toml) and installs only into fdp_gui/ (src/cpp/qt/CMakeLists.txt).
if(NOT SKBUILD)
    install(FILES COPYING DESTINATION ${CMAKE_INSTALL_DATADIR}/licenses/fdp-gui)
endif()

if(FDP_GUI_BUILD_TESTS)
    enable_testing()
    find_package(Python3 3.9 COMPONENTS Interpreter)   # mock dCache, installer tests
    if(APPLE AND Python3_Interpreter_FOUND)
        add_test(NAME macos-installer-tests COMMAND ${Python3_EXECUTABLE} ${PROJECT_SOURCE_DIR}/tests/test_installer.py)
    endif()
    if(Python3_Interpreter_FOUND)   # the wheel's entry point (pytest not needed)
        add_test(NAME wheel-launcher-tests COMMAND ${Python3_EXECUTABLE} ${PROJECT_SOURCE_DIR}/tests/test_launcher.py)
    endif()
endif()

# ---------------------------------------------------------------- fdp-qt
if(FDP_GUI_BUILD_QT)
    add_subdirectory(src/cpp/qt)
    if(NOT SKBUILD)
        install(FILES man/man1/fdp-qt.1 DESTINATION ${CMAKE_INSTALL_MANDIR}/man1)
    endif()
endif()

message(STATUS "fdp-gui ${PROJECT_VERSION}: qt=${FDP_GUI_BUILD_QT} tests=${FDP_GUI_BUILD_TESTS} core=${FDP_TOOLS_DIR}")
