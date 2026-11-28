# Phase 4 review — offline installation and catalog resolution

The local build of Native Offline TrackPlanner 0.4.0 targets Ubuntu 26.04 GNOME on amd64 with a Wayland session. One zipapp installs the editor, its private Python and Qt runtime, six sectional definitions in SQLite and their complete JSON fallback. The installer, release directories and GNOME launcher belong to the current user. The existing Qt application name and plan library path also work with this installation. [Installation and trace evidence](evidence/phase-4-lifecycle.json) · [Supported definitions](files-and-data.md#native-compatibility)

For current QTrack bundles and commands, see the [Ubuntu GNOME installation instructions](../README.md#run-on-ubuntu-gnome). The commands below reproduce the original 0.4.0 verification.

## Install, upgrade and remove

Copy the two files `trackplanner-0.4.0-ubuntu-amd64.pyz` and `trackplanner-0.4.0-ubuntu-amd64.pyz.sha256` from `dist/` to the target machine. From their directory, verify the checksum and run the installer. Use the desktop account that will run the editor.

```sh
sha256sum -c trackplanner-0.4.0-ubuntu-amd64.pyz.sha256
/usr/bin/python3 -I ./trackplanner-0.4.0-ubuntu-amd64.pyz install
gtk-launch org.trackplanner.TrackPlanner
```

The menu label is **Native Offline TrackPlanner**. The command below launches the installed program from any working directory. The status bar identifies the active catalog. Hover over it for its source path and the reason for any fallback.

```sh
"${XDG_DATA_HOME:-$HOME/.local/share}/org.trackplanner.TrackPlanner/current/trackplanner"
```

To upgrade, quit the editor, check the newer archive's SHA-256 and run its `install` command under the same account and XDG data path. The tested upgrade used the 0.4.0 command above over 0.4.0-rc.1. Previous version directories stay available until removal. To uninstall, close the editor and run the following command from the bundle directory. The plan library and Qt configuration survive removal.

```sh
/usr/bin/python3 -I ./trackplanner-0.4.0-ubuntu-amd64.pyz remove
```

## Back up and restore a library

Quit every TrackPlanner process so its SQLite connections have closed cleanly. Copy the whole database to a new backup directory. This captures names, stable IDs, committed revisions, original bytes and recorded source paths. To recover a single original export, reopen its entry and choose **File → Recover original to file…**.

```sh
data="${XDG_DATA_HOME:-$HOME/.local/share}"
backup_dir=$(mktemp -d "$HOME/TrackPlanner-backup-XXXXXXXX")
cp -- "$data/TrackPlanner/plans.sqlite3" "$backup_dir/plans.sqlite3"
sha256sum "$backup_dir/plans.sqlite3"
```

To verify a restore alongside an existing library, use a fresh XDG data directory and launch the already installed executable with that data directory. The same copy procedure can restore to an empty default library directory.

```sh
restore_dir=$(mktemp -d)
mkdir "$restore_dir/TrackPlanner"
cp -- "$backup_dir/plans.sqlite3" "$restore_dir/TrackPlanner/plans.sqlite3"
XDG_DATA_HOME="$restore_dir" "$data/org.trackplanner.TrackPlanner/current/trackplanner"
```

Qt stores its file-dialog preferences separately in `$XDG_CONFIG_HOME/QtProject.conf` (default `~/.config/QtProject.conf`). The upgrade preserved the disposable profile's file byte for byte, including view mode, history and last-visited directory. That Qt file may be shared with other Qt applications. The editor keeps selection, camera and undo history in memory.

## Review the implementation

| Entry point | What to inspect |
| --- | --- |
| [`build`](../tools/package/build.py) and [`inputs`](../tools/package/build.py) | The builder checks dependency pins and the catalog. It writes fixed-order, fixed-timestamp ZIP members, a per-file SHA-256 inventory and a sidecar archive checksum. `release.json` contains build-input hashes, versions, catalog revision and host library paths. [Component notices](../tools/package/COMPONENTS.txt) |
| [`stage_release`](../tools/package/manage.py) and [`manage`](../tools/package/manage.py) | Extract and verify regular files in a temporary directory on the target filesystem, serialize installers, and replace the stable `current` symlink after staging. The writable Qt library is a sibling directory. Unmanaged install locations or launcher collisions produce an error. |
| [`desktop_entry`](../tools/package/manage.py), [installed launcher](../tools/package/trackplanner), [bootstrap](../tools/package/start.py) and [`main`](../trackplanner/desktop.py) | Follow the absolute desktop Exec into the resolved version directory, isolated bundled interpreter and Qt Widgets main window. The desktop ID is `org.trackplanner.TrackPlanner`. The Qt application name is `TrackPlanner`. |
| [`generate`](../trackplanner/catalog_db.py), [`validate`](../trackplanner/catalog_db.py) and [catalog manifest](../trackplanner/catalog-manifest.json) | SQLite schema 1 stores revision, source digest, gauge, library IDs and widths, full definition IDs and their shape parameters. Sorted insertion into a fresh database makes generation repeatable with the tested SQLite. The validator compares the full decoded contents with the packaged dimensions and checks the database digest. |
| [`read_database`](../trackplanner/catalog_db.py), [`resolve_catalog`](../trackplanner/catalog.py) and [`active_catalog`](../trackplanner/catalog.py) | Read the installed image using SQLite URI read-only and immutable flags. Reconstruct the library/full-ID index; pin its geometry and diagnostic together for the life of the process. Missing, corrupt, stale, incomplete and unsupported-schema databases select JSON. Set `TRACKPLANNER_CATALOG=file` before launching to select JSON explicitly. |
| [`parse_plan`](../trackplanner/importer.py), [`Editor`](../trackplanner/editing.py) and [`_definition`](../trackplanner/catalog.py) | The importer, edit selector and placement use the same resolved definitions. Shape construction preserves gauge, bed width, per-route rails, connector order and outward headings for both backends. [Editing and exchange walkthrough](phase-3-review.md) |
| [`CatalogDatabaseTests`](../tests/test_catalog_db.py) and [`DesktopTests.test_both_catalogs_unavailable`](../tests/test_desktop.py) | Compare the six definitions, both real layouts and cross-backend saved revisions. Damage one catalog property at a time. Failure of both sources retains the displayed plan and previous library rows. |
| [Lifecycle driver](../tools/gnome/verify_installed.sh), [`exercise`](../tools/gnome/exercise_installed.py), [`audit`](../tools/gnome/audit_trace.py) and [`summarize`](../tools/gnome/install_report.py) | Stage real packages in disposable XDG paths, drive installed Qt controls, verify upgrade and recovery, and match each window PID with its installed executable in the full syscall trace. |

## Build and reproduce

Build on the documented Ubuntu amd64 target. Build preparation requires the Ubuntu Python 3.14.4 interpreter and standard library, its venv support, the two pinned wheels, glibc `ldd`, and the installed component copyright files selected by the builder. The tested environment had PySide6 Essentials and shiboken6 6.12.0. With the wheels in a local directory the preparation can also be performed offline.

```sh
/usr/bin/python3.14 -m venv .venv
.venv/bin/python -m pip install --no-index --find-links "$WHEELHOUSE" -r requirements.txt
.venv/bin/python -m trackplanner.catalog_db generate
.venv/bin/python -m trackplanner.catalog_db validate
.venv/bin/python tools/package/build.py 0.4.0
```

Installation uses the target's `/usr/bin/python3` and standard library. Launch uses the bundled CPython 3.14.4, shiboken6, Qt/PySide6 6.12.0, ICU 73 and private Wayland, GTK theme, decoration, shell, icon and image plugins. Ubuntu supplies the shell, `readlink`, the desktop session and shared-library ABIs. These include glibc 2.43, SQLite 3.46.1, GTK 3.24.52, Wayland client 1.24.0, graphics libraries, fontconfig and D-Bus. The release records all 89 host library paths found by `ldd`; installation checks their presence before activation. Trace evidence identifies additional desktop helper executions and mapped libraries. To inspect the full inventory before installation, run the following command from the bundle directory.

```sh
unzip -p trackplanner-0.4.0-ubuntu-amd64.pyz release.json
```

| Local package | Bytes | SHA-256 |
| --- | ---: | --- |
| 0.4.0-rc.1, upgrade-test predecessor | 51,447,816 | `ec9d82f2b8c9e9daa13ee1ff8ebd307097ab99618e40080995a67b31b23df1f5` |
| 0.4.0, Phase 4 candidate | 40,980,988 | `1ad90971a096087ddee08de4e23954a8112a6ab1d00df189467e03ffa6c9360d` |

Both packages were produced locally. The predecessor contains the initial SQLite implementation. The newer snapshot additionally checks the adjacent source hash when selecting the catalog, preflights host library paths and omits Python development archives. Two builds of the newer snapshot compared byte for byte. Each archive preserves its application source and installer. Per-file source hashes identify the two snapshots. [Recorded package identities](evidence/phase-4-lifecycle.json)

## Installed acceptance

From the checkout, the following commands run the portable/Qt suite in each mode and the installed lifecycle. Keep the two identified upgrade-test packages in `dist/` to reproduce the exact historical pair. For a fresh functional upgrade rehearsal with current inputs, the builder also accepts `0.4.0-rc.1` as a test version.

```sh
QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests -v
TRACKPLANNER_CATALOG=file QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests -v
bash tools/gnome/verify_installed.sh
```

The baseline ran 21 tests and both Phase 3 live GNOME sessions before implementation. The finished 24-test suite passed once with SQLite selected and once with file selection. The catalog tests also passed under Python with site packages disabled. Documentation validation resolved 205 repository-relative links and 96 named Python bookmarks. Installed acceptance uses the existing GNOME Wayland desktop with fresh XDG data, configuration and cache directories. A bubblewrap mount namespace hides the entire checkout, including its development environment. For UI automation only, a private read-only mount supplies a Python startup probe that schedules the Qt test driver after the production application creates its QApplication. GTK and Qt reported a portal registration warning, and the system SVG helper reported its nested sandbox was unavailable under bubblewrap. The test exercised the in-process Qt file dialogs and traced the helper under the same inherited IP restriction. The unavailable-database check temporarily moves one database in the disposable payload. [Test timer](../tools/gnome/installed_probe.py)

| Check | Observation |
| --- | --- |
| Clean install and launcher | The older archive installed locally with IP access denied. `desktop-file-validate` accepted the entry. `gtk-launch org.trackplanner.TrackPlanner` resolved the installed entry by ID. The trace followed GTK/GIO into its Exec and private Python. The QWidget process reported the matching desktop file, Qt plugin directory, backend and catalog. A second clean install of 0.4.0 also succeeded. The test exercised desktop-entry activation programmatically. A physical click in the user's app grid was outside the disposable launcher registration. |
| First use | The Qt Open dialog loaded the hosted two-straight fixture. Boundary, the 44.68884651157158° rotated part, both ends of joint 1[1]–2[0], and visible rails and marker matched the reference. The mixed import became library ID 1, **Atlas and Kato junction**. It retained its five vertices, nine tracks and three joints. A 10 mm translation moved the turnout and its attached straight together. |
| Failed update | A local archive with a damaged compressed catalog member failed during staging. The current link still identified the older release. No candidate version directory appeared. A fresh launcher process reopened the committed entry with the same name, geometry and original bytes. |
| Upgrade | With disposable source copies moved away, the newer payload reopened the saved entry at the same Qt data path. Snapshot comparison included every part pose, every connector and both indexed ends of every joint. Qt dialog settings survived the package switch. Undo, redo, save, original recovery, Save As and opening the exchanged file passed. The recovered original matched the hosted mixed SHA-256. Pixel probes checked rails, joint markers and the fitted boundary through resize, pan, zoom and fit. |
| File fallback and return to SQLite | Separate processes started with `TRACKPLANNER_CATALOG=file` and with the database moved aside. Each opened the exchanged file, edited the library entry and saved. The missing-file diagnostic identified the attempted SQLite path. A new SQLite process read the fallback-saved working revision, counts and connector endpoints. Two additional empty profiles each completed first launch, Open, Import, edit and save with their assigned fallback. After making each profile’s disposable inputs unavailable, a second process reopened its committed plan using the same backend. |
| Library restore and removal | A fresh profile reopened the backed-up database through the installed desktop entry. After removal, the test compared the surviving library with the backup byte for byte and checked that the managed release tree and desktop entry were gone. |

The desktop test applied `RestrictAddressFamilies=AF_UNIX AF_NETLINK`, `NoNewPrivileges=yes`, `SystemCallArchitectures=native` and `SystemCallFilter=~io_uring_setup` through `systemd-run --user`. A separate control attempted IPv4 and IPv6 stream and datagram sockets and confirmed all four were denied. Install and remove commands ran under `strace -f -yy -s 160`. Runtime traces began at `gtk-launch` or the direct installed command under `strace -f -yy -s 250` and followed all descendants through exit. The exact commands, environment, working directory and mount arguments are in the [lifecycle driver](../tools/gnome/verify_installed.sh).

The final run recorded **12 installed window sessions**, including 11 activations by desktop ID and one direct command from `/`. Across 8,638 traced tasks, audits found **zero IP attempts, application listeners, custom socket peers, browser processes or browser mappings**. The six independent installer traces contained zero socket operations. Their root exit statuses were zero for two clean installations, the successful update and both removals, and one for the deliberately damaged upgrade.

Ubuntu 26.04.1 LTS ran GNOME Shell 50.1, Qt Wayland 6.12.0, systemd 259.9 and strace 6.19. The post-upgrade pixel check used DP-1 at 133⅓% and resized the canvas from 720 × 601 to 2600 × 1420 logical pixels. The disabled-backend window reported HDMI-1 at 100%. The missing-backend window reported DP-1 and a window scale of 1.0 at sampling time. The record preserves these window measurements individually. [Installed post-upgrade rendering](images/phase-4-installed.png)

Ordinary Unix-domain IPC included Wayland, the session and system buses, accessibility, GVfs and account lookup. The audits also inspected successful executions and executable mappings for browser engines and webviews. The evidence retains separate installer and application audits, trace hashes, backend diagnostics and complete model snapshots. Support covers this Ubuntu GNOME Wayland target and the six catalog definitions. [Machine-readable results](evidence/phase-4-lifecycle.json)

The 0.7.0 bundle adds editable catalog records, circuit-separated parts, an expanding workspace and a measurement grid. [Qt and catalog maintenance guide](qt-and-catalog-review.md) · [Current installed check](sectional-track-crosscheck.md#verification)

The 0.8.0 bundle adds native elevation planning and a parallel icon-grid catalog. [Installed elevation and grid verification](elevation-workshop.md#review-and-reproduce)
