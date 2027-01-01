if(SKBUILD AND UNIX AND NOT APPLE)
    # Wheel: Qt6::Gui's link interface adds OpenGL (GLVND: libOpenGL, libGLX),
    # which fdp-qt never calls.  auditwheel would copy those and libGLdispatch
    # into the wheel, and a second libGLdispatch next to the system one that
    # PySide6's QtGui loads crashes at start (G9).  FindWrapOpenGL.cmake stops
    # when this target exists, so no GL library is linked at all.
    add_library(WrapOpenGL::WrapOpenGL INTERFACE IMPORTED)
endif()
find_package(Qt6 6.2 REQUIRED COMPONENTS Widgets Test)
set(CMAKE_AUTOMOC ON)

add_library(fdp_qt_lib STATIC
    Job.cpp
    JsonTree.cpp
    TransferQueue.cpp
    RemoteBrowser.cpp
    MetadataPanel.cpp
    MetaCatBrowser.cpp
    DeclareDialog.cpp
    TokenStatusWidget.cpp
    SettingsDialog.cpp
    MainWindow.cpp
)
target_include_directories(fdp_qt_lib PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
target_link_libraries(fdp_qt_lib PUBLIC FDP::fdp Qt6::Widgets)
set_target_properties(fdp_qt_lib PROPERTIES AUTOMOC ON)

# Application icon (master: data/icon/fdp-v2.icns).  macOS: the .icns in the
# bundle's Resources; Windows: fdp-qt.rc embeds data/icon/fdp-v2.ico; all
# platforms: PNGs in the Qt resource :/icons for QApplication::setWindowIcon
# (Linux title bar / task bar, which have no bundle icon).
set(FDP_QT_ICNS ${PROJECT_SOURCE_DIR}/data/icon/fdp-v2.icns)
set_source_files_properties(${FDP_QT_ICNS} PROPERTIES MACOSX_PACKAGE_LOCATION Resources)
set(FDP_QT_PLATFORM_SOURCES)
if(APPLE)
    list(APPEND FDP_QT_PLATFORM_SOURCES ${FDP_QT_ICNS})
elseif(WIN32)
    list(APPEND FDP_QT_PLATFORM_SOURCES fdp-qt.rc)
endif()
# The wheel holds a plain executable: a bundle would need Qt inside it.
if(SKBUILD)
    set(FDP_QT_BUNDLE)
else()
    set(FDP_QT_BUNDLE MACOSX_BUNDLE)
endif()
qt_add_executable(fdp-qt WIN32 ${FDP_QT_BUNDLE} main.cpp ${FDP_QT_PLATFORM_SOURCES})
target_link_libraries(fdp-qt PRIVATE fdp_qt_lib)
target_compile_definitions(fdp-qt PRIVATE FDP_GUI_VERSION="${PROJECT_VERSION}")
qt_add_resources(fdp-qt "fdp_qt_icons" PREFIX "/"
    FILES icons/fdp-16.png icons/fdp-32.png icons/fdp-128.png icons/fdp-256.png icons/fdp-512.png)
set_target_properties(fdp-qt PROPERTIES
    MACOSX_BUNDLE_ICON_FILE fdp-v2.icns
    MACOSX_BUNDLE_BUNDLE_NAME "FDP Transfer"
    MACOSX_BUNDLE_GUI_IDENTIFIER "gov.fnal.fdp.qt"
    MACOSX_BUNDLE_BUNDLE_VERSION ${PROJECT_VERSION}
    MACOSX_BUNDLE_SHORT_VERSION_STRING ${PROJECT_VERSION}
)
# Installed RPATH: libfdp from <prefix>/lib (the bundle's executable is three
# levels below <prefix> in fdp-qt.app/Contents/MacOS, not one), plus the
# directories it was linked from outside the system paths, e.g. a private
# Qt in ~/Qt (aqtinstall).
if(SKBUILD)
    # Wheel (docs/PYPI.md): fdp_gui/bin/fdp-qt, its own libfdp in fdp_gui/lib,
    # and Qt from PySide6-Essentials in the same site-packages
    # (site-packages/PySide6/Qt/lib); fdp_gui._launcher covers other layouts.
    # No build-tree paths in the run path, Qt is not copied into the wheel.
    if(APPLE)
        set(_o "@loader_path")
    else()
        set(_o "$ORIGIN")
        # Only the libraries fdp-qt itself uses (not libGL etc. from Qt6::Gui's
        # link interface), so the wheel repair has nothing else to look for.
        target_link_options(fdp-qt PRIVATE "LINKER:--as-needed")
    endif()
    set_target_properties(fdp-qt PROPERTIES
        INSTALL_RPATH "${_o}/../lib;${_o}/../../PySide6/Qt/lib"
        INSTALL_RPATH_USE_LINK_PATH OFF)
    install(TARGETS fdp-qt RUNTIME DESTINATION fdp_gui/bin)
    install(TARGETS fdp LIBRARY DESTINATION fdp_gui/lib RUNTIME DESTINATION fdp_gui/lib)
else()
    if(APPLE)
        set_target_properties(fdp-qt PROPERTIES INSTALL_RPATH "@executable_path/../../../${CMAKE_INSTALL_LIBDIR}")
    endif()
    set_target_properties(fdp-qt PROPERTIES INSTALL_RPATH_USE_LINK_PATH ON)
    install(TARGETS fdp-qt BUNDLE DESTINATION . RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR})
endif()

# Qt loads its platform plugin from platforms\ next to the exe. vcpkg's applocal
# step copies the Qt DLLs but no plugins, so without this fdp-qt cannot start and
# fdp-qt-tests (-platform offscreen) hangs on the "no platform plugin" abort.
if(WIN32)
    foreach(plugin IN ITEMS QWindowsIntegrationPlugin:platforms QOffscreenIntegrationPlugin:platforms
                            QModernWindowsStylePlugin:styles)
        string(REPLACE ":" ";" plugin "${plugin}")
        list(GET plugin 0 target)
        list(GET plugin 1 subdir)
        if(TARGET Qt6::${target})
            add_custom_command(TARGET fdp-qt POST_BUILD
                COMMAND ${CMAKE_COMMAND} -E make_directory "$<TARGET_FILE_DIR:fdp-qt>/${subdir}"
                COMMAND ${CMAKE_COMMAND} -E copy_if_different "$<TARGET_FILE:Qt6::${target}>"
                        "$<TARGET_FILE_DIR:fdp-qt>/${subdir}/")
        endif()
    endforeach()
endif()

if(FDP_GUI_BUILD_TESTS)
    find_package(Qt6 REQUIRED COMPONENTS Test Network)   # Network: free ports for the mock server (tests only)
    add_executable(fdp-qt-tests test_qt.cpp)
    target_link_libraries(fdp-qt-tests PRIVATE fdp_qt_lib Qt6::Test Qt6::Network)
    # The RemoteBrowser test runs the mock dCache of fdp-tools (tests/python) when a Python is configured.
    if(Python3_EXECUTABLE)
        # Forward slashes: a Windows path with backslashes is not a valid C string.
        file(TO_CMAKE_PATH "${Python3_EXECUTABLE}" _fdp_test_python)
        file(TO_CMAKE_PATH "${FDP_TOOLS_DIR}/tests/python/mock_dcache.py" _fdp_test_mock)
        target_compile_definitions(fdp-qt-tests PRIVATE FDP_TEST_PYTHON="${_fdp_test_python}"
                                   FDP_TEST_MOCK_DCACHE="${_fdp_test_mock}")
    endif()
    add_test(NAME fdp-qt-tests COMMAND fdp-qt-tests -platform offscreen)
endif()
