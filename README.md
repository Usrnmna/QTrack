# QTrack

[![QTrack CI status on main](https://github.com/Usrnmna/QTrack/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Usrnmna/QTrack/actions/workflows/ci.yml)
[![Python 3.14.4](https://img.shields.io/badge/Python-3.14.4-3776AB)](.python-version)
[![Qt 6.12.0](https://img.shields.io/badge/Qt-6.12.0-2C7A36)](requirements.txt)
[![License: GPLv3](https://img.shields.io/badge/License-GPLv3-blue)](LICENSE)

QTrack lets model railroad planners browse sectional track, see how each part is shaped, and assemble a layout on Ubuntu GNOME. Select a scale, browse related parts, and compare dimensions in metric or imperial units. Plan inclines and declines, dimension risers and decks, and check bridge clearance. Plans, catalog definitions and icons are available offline.

| Scale | Available track |
| --- | --- |
| G | 27 PIKO parts including the R3/R5 curved turnouts, plus 22 LGB brass sections. [PIKO dimensions](docs/piko-g-track.md) · [LGB inventory](docs/sectional-track-crosscheck.md#lgb-and-piko-g) |
| N | Atlas, Bachmann, Fleischmann, Kato, Life-Like, Minitrix, PECO and TOMIX, including the 140 mm and 280 mm slab straights. |
| HO | Atlas, Bachmann, Fleischmann, Kato, Life-Like, PECO, PIKO, Roco and Tillig sectional track. |
| O | Lionel FasTrack, Lionel tubular, M.T.H. RealTrax and ScaleTrax. Curves display the O designation and center-rail radius. [Included O curves and circuits](docs/sectional-track-crosscheck.md#o-gauge) |
| OO | Hornby and PECO Setrack. |
| S | American Flyer FasTrack and MTH S-Trax. |
| Z | Atlas Code 55. |

![Native track catalog with rail diagrams, dimensions and manufacturer numbers grouped by track type and product series](docs/images/track-catalog.png)

## Browse track and choose units

The controls below describe the development checkout. The [frozen 0.9.0-rc.1 notes](docs/releases/0.9.0-rc.1.md) identify the earlier candidate and its tested capabilities.

**Track catalog** opens at startup. Choose **Scale** and **Circuit**, then browse the expandable groups or filter by track system. Search by track type, dimension, family such as O36, or product number. Select a row for a larger track symbol, gauge and connector count. The same rail geometry is used in the browser and on the layout. [Supported parts and dimensional sources](docs/files-and-data.md#native-compatibility)

**Units** switches between millimeters, centimeters, meters, inches and feet. Position and boundary fields accept a bare number in the selected unit or an explicit measurement such as `38.1 mm`, `3/8 in` or `1 ft 6 in`. Whole values display as `38` and fractional values as `38.1`. The desktop remembers the display preference. Version 3 files store Cartesian meters and degrees.

In the editor, click a connector or choose it from **Moving connector**, then open **Browse track catalog…**. The menu shows compatible parts for that free endpoint. Select the new part’s connector and choose **Attach to selected connector**. A single Undo removes the addition and its joint. **Clear track selection** restores browsing across scales. Read-only inspection also supports connector filtering.

The white workspace frames the entire trackbed, including track extending past the drawn board. Press **F** to fit the whole layout after zooming or panning. Select **Show grid** below the canvas for faint square guides anchored at the layout origin. The lower-left label gives the distance between lines in the selected units. The preference survives restart.

Choose a category beside the **Catalog list** table. **Switches** and **Curved switches** have separate tabs. **All tracks** clears the category and retains the browsing filters. In **Type grid**, open a category, a track system when several match, and a named family when available. **Back** returns keyboard focus to the tile that opened the page. **Home** returns to categories.

While editing, open **Track catalog → Type grid** to keep the tiles beside the canvas. Drag an article onto the layout. A free drop places its center at the pointer. Near an eligible open connector, the outline rotates into its final position and a square marks the target. The nearest open end within 14 logical pixels wins, with equal distances resolved by part ID and connector index. Release to place one section and its joint together. Escape cancels the drag. The same tile stays selected for another drop. For click placement, select the article, choose **Place on canvas…**, then click its center.

![Two PIKO 35213 curves on the canvas and a 35214 outline during a drag from the R3 grid](docs/images/catalog-type-grid.png)

**Edit → Preferences… → Catalog** sets the startup scale and preferred view. A fresh profile opens at **Any scale** and includes every system. Uncheck a brand to omit all its systems or expand it to omit individual systems. Quick placement, the list and the grid use the same exclusions. Opening a saved plan still resolves its track from the full catalog. Changing the scale in the browser affects the current session.

## Run on Ubuntu GNOME

Use the local 0.8.1 bundle on Ubuntu 26.04 amd64 with GNOME Wayland. From the directory containing the bundle and its checksum, run the following commands. The same install command upgrades an earlier installation. The runtime and catalogs are included.

```sh
sha256sum -c qtrack-0.8.1-ubuntu-amd64.pyz.sha256
/usr/bin/python3 -I ./qtrack-0.8.1-ubuntu-amd64.pyz install
gtk-launch org.trackplanner.TrackPlanner
```

QTrack keeps the existing GNOME launcher ID, plan library location and display preferences when upgrading from Native Offline TrackPlanner.

Select **QTrack** in Applications or launch `"${XDG_DATA_HOME:-$HOME/.local/share}/org.trackplanner.TrackPlanner/current/qtrack"` directly. The status bar shows the catalog backend and its tooltip gives the installed path. SQLite is the default. Set `TRACKPLANNER_CATALOG=file` before launch to use the packaged JSON. [Build the bundle, back up, restore and uninstall](docs/phase-4-review.md)

Choose **Open…** (Ctrl+O) for read-only inspection or **Import to library…** to keep a local copy. Try the [mixed Atlas and Kato export](tests/fixtures/mixed-junction.trackapp). Select a row in **Library** to **Rename…** or **Reopen** it. The library retains the original bytes and lists the name and part count after restart. On Ubuntu the default file is `~/.local/share/TrackPlanner/plans.sqlite3`. Both Open and Import preserve the selected source file.

## Edit a layout

1. Choose **File → New layout…** to start a board. For an inspected file, choose **File → Create editable local copy**. For a reopened library entry, choose **Edit → Edit library plan**.
2. Choose a catalog definition, click **Place on canvas…**, then click its center. Click a track to see its connector indices. Drag it or enter X, Y and rotation and click **Apply pose**. Its connected group moves with it.
3. Select the moving connector and the fixed part and connector, then click **Snap and join**. **Disconnect** releases the selected connector. **Edit boundary…** accepts one ordered coordinate pair per line in the selected unit. **View → Parts list** shows required, owned and missing counts by definition and the total number placed.
4. Use **Edit → Undo** or **Redo** for a complete gesture. A title asterisk marks unsaved changes. **File → Save to library** commits them. **File → Save native copy as…** writes a portable plan. **Export .trackapp as…** exchanges sectional layouts with v3 readers. **File → Recover original to file…** retrieves the exact original import, or the first save of a newly created layout.

In the development checkout, **View → Measure track…** measures a route in an open or editable layout. Choose the first part and its direction, then **Add section**. At a turnout, choose the exit for the route. **Along track** follows the rail centerline. **Straight-line** measures between the same two endpoints. **Remove last** backs up one section. Closing the dialog discards the measurement draft.

If a recorded joint blocks a library save or export, **Locate joint** frames the two ends. The **A** ring and **B** square identify the connectors named in the message, even when they overlap. Select the moving part and connector in the layout editor, choose **Disconnect**, select the fixed part and connector, and choose **Snap and join**. Retry the original Save or Export.

**Edit → Preferences… → Layout** sets the maximum joint gap in millimeters or inches and the maximum heading error in degrees. The defaults are **0.0001 mm** (about **0.000003937 in**) and **0.000001°**. A recorded joint blocks Save or Export only when a measured discrepancy exceeds its limit. Matching the limit passes that check. Changing the display unit preserves the physical gap setting. **Restore default joint limits** restores both thresholds.

![Layout Preferences showing independent joint gap and heading limits and the gap unit selector](docs/images/joint-limits.png)

### Design a board and route

In the development checkout, **Edit → Shape board…** fits a board around the trackbeds and adds measured openings. **Draw flex track…** creates a straight, circular arc or freehand section. **Close track gap…** previews an indexed connection using sectional pieces or flex. In **View → Elevation workshop**, use **Design helix…** to lay out repeated turns and check the clearance between decks. Save these designs to the library or a native `.trackplan` file. [Construction controls and measurements](docs/construction-workshop.md) · [Two-turn helix with a board opening](docs/examples/helix-board.trackplan)

### Copy connected track

Choose **Edit → Copy track sections…** (Ctrl+C) and check the instance IDs to copy. Copying retains the relative positions, rotations, internal indexed joints, and complete elevation profiles with their structures. The status bar identifies omitted external joints and partial profiles. Open an editable destination in the same window, choose **Edit → Paste track sections…** (Ctrl+V), and click the new center of the first copied section. One Undo removes the whole group. Redo restores its assigned IDs and joints.

### Count stock and shortages

Open **View → Personal track inventory…**. Search by qualified part ID or article number, select a row, enter the number of individual pieces on hand and choose **Update stock**. Stock is local to the library and shared across its plans. Each plan compares its own requirements with the full stock count. For an article with three pieces on hand, a plan requiring two shows zero missing and a plan requiring five shows two missing. Articles in a mixed pack retain separate counts for each geometry.

![Personal inventory with five Atlas straights required, three owned and two missing](docs/images/owned-stock.png)

Drag empty canvas to pan, scroll to zoom about the pointer, or press **F** to fit. Orange dots mark saved joints.

To run the editor with the verified Linux address-family restriction, use the following command from the repository root in the logged-in desktop session.

```sh
systemd-run --user --wait --collect --working-directory="$PWD" \
  -p 'RestrictAddressFamilies=AF_UNIX AF_NETLINK' -p NoNewPrivileges=yes \
  -p SystemCallArchitectures=native -p 'SystemCallFilter=~io_uring_setup' \
  "$PWD/.venv/bin/python" -m qtrack
```

## Plan an incline or overpass

Open the [Garden overpass example](docs/examples/garden-overpass.trackplan) and choose **View → Elevation workshop**. In an editable plan, use **Add profile…** to select a connected route and enter its starting and ending railhead heights. Use **Add structure…** to place a riser, pier, platform or bridge. The side profile and plan update together. **Save to library** and **Save native copy as…** preserve the vertical design. [Elevation controls, grade calculation and clearances](docs/elevation-workshop.md)

## Verification and documentation

[QTrack CI](.github/workflows/ci.yml) runs on pushes and pull requests. One job checks the editable catalog records against the packaged catalogs. Two regression jobs run the portable and Qt tests offscreen, once with SQLite and once with the JSON file backend. The [installed GNOME checks](tools/gnome/verify_installed.sh) exercise the desktop session and trace socket use separately.

The 0.8.0 → QTrack 0.8.1 upgrade passed on GNOME 50.1 with Qt 6.12.0 on Wayland. Each catalog backend reopened the same nine-part plan with all three joints after the source copy was moved. Both launches displayed **Atlas and Kato junction — QTrack** and recorded zero IP socket attempts or listeners. To repeat the [installed upgrade check](tools/gnome/verify_installed.sh), place both bundles in `dist/` and run `bash tools/gnome/verify_installed.sh qtrack`. Build the current bundle with `.venv/bin/python tools/package/build.py 0.8.1` in the [pinned Ubuntu build environment](docs/phase-4-review.md#build-and-reproduce).

The working catalog has 906 planning definitions across 42 system records. The [turnout drawing review](docs/turnout-drawing-review.md) identifies 184 placeable additions and records what the remaining 128 need. The [manufacturer review](docs/manufacturer-track-review.md) lists verified additions and open geometry questions. The [Source catalog review](docs/source-catalog-review.md) covers the source systems and features reserved for later phases. Edit [track systems in YAML](catalog/systems.yaml) and [section dimensions in TOML](catalog/parts). See the [manufacturer cross-check, circuit rules and installed verification](docs/sectional-track-crosscheck.md) and the [Qt and editable catalog maintenance guide](docs/qt-and-catalog-review.md).

The 0.6.0 PIKO catalog passed the portable and Qt suites with SQLite and JSON (33 tests each). A restricted GNOME installation saved a PIKO turnout-to-curve joint and reopened it through JSON with zero endpoint gap. Both launches recorded zero IP socket attempts. [PIKO geometry, research gaps and installed verification](docs/piko-g-track.md)

The 0.5.0 bundle upgraded a disposable installation of 0.4.0 on Ubuntu GNOME Wayland. The installed editor reopened the saved N-scale layout, filtered an O-gauge connector to FasTrack, attached an O36 curve, and reopened it with the JSON catalog in a second process. Entering `1 ft 6 in` produced `457.2 mm`, `45.72 cm`, `0.4572 m`, `18 in` and `1.5 ft`. Both installed browser sessions recorded zero IP socket attempts. Run `bash tools/gnome/verify_installed.sh catalog` with the two bundles in `dist/` to reproduce. [Installed measurements and trace results](docs/evidence/catalog-browser.json) · [Left and right curved turnout symbols](docs/images/curved-points.png)

The editor passed two independent launches on Ubuntu 26.04.1, GNOME 50.1 and Qt Wayland. The edit run used DP-1 at 133⅓% window scale. The restart used HDMI-1 at 100%. Both traces recorded zero IP socket attempts, application listeners, custom socket peers or browser engines. Library saves, rollback, backup recovery, export and the hosted round trip are documented in the [Phase 3 walkthrough](docs/phase-3-review.md). Phase 4 verified an offline install and upgrade on that desktop, including library preservation, catalog fallback and recovery after a damaged update. Other operating systems remain unverified. [Installed package and trace results](docs/phase-4-review.md)

| Document | Contents |
| --- | --- |
| [Offline installation and upgrade](docs/phase-4-review.md) | Package hashes, installation commands, catalog selection, backup and installed GNOME evidence |
| [Files, catalogs and plan format](docs/files-and-data.md) | Export fields, supported definition and compatible connector ordering |
| [Offline implementation](docs/offline-implementation.md) | Native runtime, offline boundaries and earlier hosted tests |
| [Hosted application architecture](docs/application-architecture.md) | Original browser application's screens, geometry and storage |
| [Phased implementation plan](docs/superpowers/plans/2026-11-27-offline-trackplanner.md) | Viewer, library, editor and Ubuntu installation milestones |
| [Completed workflows](docs/completed-workflows.md) | Features and verification for milestones 1–3, including the scope of the frozen installed candidate |
| [QTrack roadmap](ROADMAP.md) | Phase 6 deliverables, remaining Preferences work and verification criteria |
| [Future goals and implementation estimates](docs/future-goals.md) | Feature proposals, current coverage, difficulty and work required |

## Connect a checkout to GitHub

For a local project without Git history, run `git init -b main` from the project root. For a checkout without an `origin`, replace `OWNER/REPOSITORY` with the intended GitHub repository and run the following commands.

```sh
git remote add origin https://github.com/OWNER/REPOSITORY.git
git remote -v
git status --short --untracked-files=all
```

Review the listed files before staging a first commit. The [ignore rules](.gitignore) exclude private layouts, plan libraries, bundles and local verification traces. The two public test exports, garden example and packaged catalog are included. The [Git attributes](.gitattributes) preserve fixture bytes and identify binary assets.
