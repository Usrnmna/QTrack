# Install, build and verify QTrack on Ubuntu

Both local release formats target Ubuntu 26.04 amd64 with GNOME Wayland and include the private Python and Qt runtime, both catalogs and the practice layouts. [Current candidate notes](releases/0.9.0-rc.2.md)

## Install, upgrade and remove

Follow the [APT installation commands](../README.md#run-on-ubuntu-gnome) for the Debian package. It registers `/usr/bin/qtrack` and a GNOME Applications entry. APT tracks upgrades. Use `sudo apt remove qtrack` to remove it. Plans and preferences are kept in the desktop user's profile.

For a per-user installation, quit QTrack, verify the zipapp sidecar and run the installer as the desktop user. Installing a newer zipapp under the same XDG data directory updates its managed launcher.

```sh
sha256sum -c qtrack-0.9.0-rc.2-ubuntu-amd64.pyz.sha256
/usr/bin/python3 -I ./qtrack-0.9.0-rc.2-ubuntu-amd64.pyz install
gtk-launch org.trackplanner.TrackPlanner
```

The per-user launcher is `"${XDG_DATA_HOME:-$HOME/.local/share}/org.trackplanner.TrackPlanner/current/qtrack"`. Use the zipapp's `remove` command to remove its installation and launcher. If both packages are present, the per-user menu entry takes precedence.

## Back up and restore a library

Quit every QTrack process so its SQLite connections have closed cleanly. Copy the whole database to a new backup directory. This captures names, stable IDs, committed revisions, original bytes and recorded source paths. To recover a single original export, reopen its entry and choose **File → Recover original to file…**.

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

Library backups include committed revisions, original imports and personal inventory. Preferences live separately under the XDG configuration directory.

## Build and reproduce

The Ubuntu 26.04 amd64 build uses system Python 3.14.4, system PyYAML and the pinned Qt wheels. The builder checks runtime versions, shared libraries, notices and catalog parity. Debian packaging additionally uses `dpkg-query` and `dpkg-deb`. [Bundle builder](../tools/package/build.py) · [Debian builder](../tools/package/build_deb.py) · [Component notices](../tools/package/COMPONENTS.txt)

```sh
/usr/bin/python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
/usr/bin/python3 tools/catalog_records.py check
.venv/bin/python tools/package/build.py 0.9.0-rc.2
/usr/bin/python3 tools/package/build_deb.py dist/qtrack-0.9.0-rc.2-ubuntu-amd64.pyz
(cd dist && sha256sum -c qtrack-0.9.0-rc.2-ubuntu-amd64.pyz.sha256 && sha256sum -c qtrack_0.9.0~rc.2_amd64.deb.sha256)
```

Use a separate `--output` directory for the second build of each artifact and compare with `cmp`. For offline wheel installation use `pip install --no-index --find-links "$WHEELHOUSE" -r requirements.txt`. The zipapp's `release.json` records the payload hashes and target host libraries. Debian installs that manifest under `/usr/lib/qtrack/`. The Debian tilde version sorts before the final release.

## Installed acceptance

Qualify upgrades in a disposable profile. Move the original import away, reopen the saved revision with each backend, exercise the installed desktop controls and audit socket traces for the exact artifact. [RC2 checks and pending qualification](releases/0.9.0-rc.2.md) · [Frozen RC1 qualification](releases/0.9.0-rc.1.md#package-and-qualification) · [Lifecycle driver](../tools/gnome/verify_installed.sh)

The original 0.4.0 zipapp lifecycle covered rejection of a damaged update, automatic fallback, library restoration and removal. Twelve installed window sessions and six installer traces recorded zero IP socket attempts. The evidence includes package hashes, process audits and saved snapshots. [Original lifecycle evidence](evidence/phase-4-lifecycle.json) · [Original post-upgrade screenshot](images/phase-4-installed.png)
