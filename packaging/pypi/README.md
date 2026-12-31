# Fermi Data Platform GUI (fdp-qt)

`fdp-qt` is a desktop program for the
[Fermi Data Platform](https://fnal-scd.github.io/fdpdocs/) (FDP):

- **Storage browser:** browse the FDP dCache (`amsc.fnal.gov`) next to a local
  directory; download, upload, delete and create directories. Transfers run in
  a queue and are verified with adler32.
- **Metadata:** generate, validate and declare MetaCat / AmSC metadata for
  files; browse namespaces and datasets, run MQL queries.
- **Tokens:** bearer tokens per role through `htgettoken`. When a browser
  login is needed, the program shows the address to open.

## Install

```sh
python3 -m pip install Fermi-Data-Platform-GUI
fdp-qt
```

or as an application of its own: `pipx install Fermi-Data-Platform-GUI`.

Wheels: Linux x86_64 (glibc 2.28 or later: EL 8+, Ubuntu 20.04+), Linux aarch64
(glibc 2.39 or later: Ubuntu 24.04+), macOS 14+ on Apple silicon; Python 3.9 and
later. Windows 10/11: through WSL2 (WSLg), with the Linux package.

Qt 6 comes from [PySide6-Essentials](https://pypi.org/project/PySide6-Essentials/),
which pip installs as a dependency (about 80 MB). It is not copied into this
package.

**Linux:** Qt needs the usual desktop libraries, and the dependency `gssapi`
(Kerberos, used by `htgettoken`) is compiled during installation:

```sh
sudo dnf install gcc krb5-devel python3-devel libxkbcommon-x11 xcb-util-cursor     # RHEL, AlmaLinux, Fedora
sudo apt install gcc libkrb5-dev python3-dev libxkbcommon-x11-0 libxcb-cursor0     # Debian, Ubuntu
```

**`htgettoken`:** this package depends on
[Fermi-Data-Platform-htgettoken](https://pypi.org/project/Fermi-Data-Platform-htgettoken/).
The PyPI project called `htgettoken` is the upstream version and installs the same
module. If you have it in the same environment, remove it first
(`pip uninstall htgettoken`).

**Command-line tools:** `pip install "Fermi-Data-Platform-GUI[tools]"` also installs
[Fermi-Data-Platform-Tools](https://pypi.org/project/Fermi-Data-Platform-Tools/)
(`fdp-ls`, `fdp-get`, `fdp-put`, ... and the Python API `fdptools`).

## Use

```sh
fdp-qt                                          # public area of the FDP
fdp-qt -r /amsc/dune/scratch/$USER -l ~/data    # start in these directories
fdp-qt --tab metacat                            # open on the MetaCat browser
fdp-qt --help
```

Settings are those of the command-line tools: `~/.config/fdp/fdp.yaml`, a `.env`
file, `FDP_*` environment variables, and `--set KEY=VALUE` on the command line,
in increasing priority.

## Links

- Source, building from source, macOS application: <https://github.com/normanajn/Fermi-Data-Platform-GUI>
- Command-line tools and library: <https://github.com/normanajn/Fermi-Data-Platform-Tools>
- License: Fermilab BSD 3-Clause (COPYING). Qt is licensed separately
  under the LGPL v3 through PySide6-Essentials.
