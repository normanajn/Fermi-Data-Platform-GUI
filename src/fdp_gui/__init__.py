"""Fermi-Data-Platform-GUI: the fdp-qt program, packaged for pip.

The package holds the compiled program (``fdp_gui/bin/fdp-qt``) and its private
copy of libfdp (``fdp_gui/lib``).  Qt 6 comes from the PySide6-Essentials
distribution; ``fdp_gui._launcher`` starts the program with it (docs/PYPI.md).
"""
from importlib import metadata as _md

try:
    __version__ = _md.version("Fermi-Data-Platform-GUI")
except _md.PackageNotFoundError:   # source tree
    __version__ = "0+unknown"
