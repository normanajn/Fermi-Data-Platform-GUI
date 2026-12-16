# Using the FDP GUIs

Configuration, roles and tokens are shared with the `fdp-*` tools; see
`extern/fdp-tools/docs/USAGE.md`.  `config/fdp.yaml` here is a link to the
reference configuration of the pinned Tools version, used when an application is
started from this directory; otherwise `~/.config/fdp/fdp.yaml` applies.

## fdp-qt (Linux, macOS, Windows)

```sh
./start-fdp-qt.sh --remote /amsc/public/treasure/aoj/data --local ~/data
```

- **Left:** local files. **Right:** the FDP directory (path field accepts
  `/amsc/...`, `public/dune` or URLs).
- **Upload:** drop local files on the FDP pane, or select them and press
  *Upload*. You choose between skipping existing remote files and replacing
  them.
- **Download:** drag FDP entries to the local pane, double-click a file, or
  use *Download*. Existing local files are skipped.
- **Transfers tab:** progress and rate; right-click to cancel, retry or clear.
- **Metadata tab:** storage details and the MetaCat record of the selected
  file (matched by `fn.path`).
- **MetaCat tab:** namespaces, datasets and files, MQL queries, and *Log in*
  for declaring.
- **Declare...** (toolbar or context menu): generate, validate and declare
  records for the selection.
- **Role / Get token:** token lifetime per role. A login URL appears in a
  dialog when htgettoken needs a browser.
- **File → Settings:** endpoints, roles, transfer options, saved as YAML.
  **Help → Diagnostics** runs the `fdp-diag` checks.

## FDP Browser (macOS 14+)

```sh
./start-fdp-browser.sh --path /amsc/public/treasure/aoj/data
```

- **Sidebar:** locations, projects from the roles map, the token state of
  each role (right-click → get token), and the MetaCat session.
- **Table:** sortable listing. Double-click a folder to enter it. Drop Finder
  files to upload.
- **Toolbar:** Download (choose a folder), Upload (optionally replace),
  New Folder, Delete, Declare, MetaCat window, Tokens menu, Inspector.
- **Inspector:** storage details and the MetaCat record.
- **Bottom panel:** transfers (cancel) and log.
- **Settings (⌘,):** saved to `~/.config/fdp/fdp.yaml`.

Stop the GUIs with `./stop-fdp-qt.sh` / `./stop-fdp-browser.sh`.
