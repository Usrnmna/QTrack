# QTrack

[![QTrack CI status on main](https://github.com/Usrnmna/QTrack/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Usrnmna/QTrack/actions/workflows/ci.yml)
[![Python 3.14.4](https://img.shields.io/badge/Python-3.14.4-3776AB)](.python-version)
[![Qt 6.12.0](https://img.shields.io/badge/Qt-6.12.0-2C7A36)](requirements.txt)
[![License: GPLv3](https://img.shields.io/badge/License-GPLv3-blue)](LICENSE)

QTrack lets model railroad planners browse sectional track, see how each part is shaped, and assemble a layout on Ubuntu GNOME. Drag track from the catalog onto the board, snap sections together and compare dimensions in metric or imperial units. Plan inclines and declines, dimension risers and decks, and check bridge clearance. Plans, catalog definitions and icons are available offline.

| Scale | Available track |
| --- | --- |
| G | 27 PIKO parts including the R3/R5 curved turnouts, plus 34 LGB sections. [PIKO dimensions](docs/piko-g-track.md) · [LGB inventory](docs/sectional-track-crosscheck.md#lgb-and-piko-g) |
| N | Atlas, Bachmann, Fleischmann, Kato, Life-Like, Minitrix, PECO and TOMIX, including slab straights and the Kato 20-045 conversion track for a Minitrix connection. |
| HO | Atlas, Bachmann, Fleischmann, Kato, Life-Like, PECO, PIKO, Roco and Tillig sectional track. |
| O | Lionel FasTrack, Lionel tubular, M.T.H. RealTrax and ScaleTrax. Curves display the O designation and center-rail radius. [Included O curves and circuits](docs/sectional-track-crosscheck.md#o-gauge) |
| OO | Hornby and PECO Setrack. |
| S | American Flyer FasTrack and MTH S-Trax. |
| TT | Hornby TT:120 TT8002 straight and TT8003 first-radius curve on 12 mm gauge. [Closed oval](tests/fixtures/hornby-tt-oval.trackplan) |
| Z | Atlas Code 55. |
| Toy | BRIO 33341 wooden straight with a pin and socket. [Dimensions and mating ends](docs/indexed-track-interfaces.md) |

![First-launch catalog beside the editable board, with the second straight aligned at the highlighted connector](docs/images/first-drag.png)

## Browse track and choose units

The controls below describe the development checkout. The [frozen 0.9.0-rc.1 notes](docs/releases/0.9.0-rc.1.md) identify the earlier candidate and its tested capabilities.

With an empty library, QTrack opens an editable **Untitled layout** beside the catalog. Drag a visible article onto the board. Drag the next article near an open connector and release when the outline aligns. **Undo** removes the last piece and its joint together. To narrow the list, choose **Scale**, **Circuit** or a track system. Search by track type, dimension, family such as O36, or product number. Select a row for a larger track symbol, gauge and connector count. The same rail geometry is used in the browser and on the layout. [Supported parts and dimensional sources](docs/files-and-data.md#native-compatibility)

**Units** switches between millimeters, centimeters, meters, inches and feet. Position and boundary fields accept a bare number in the selected unit or an explicit measurement such as `38.1 mm`, `3/8 in` or `1 ft 6 in`. Inch measurements use the nearest 1/64-inch ruler mark. A 62 mm straight reads `≈2 7/16 in`. An exact quarter inch reads `1/4 in`. Editable dimensions and joint tolerances retain their precision, and entries such as `1/3 in` are accepted. The desktop remembers the display preference. Version 3 files store Cartesian meters and degrees.

In the editor, click a connector or choose it from **Moving connector**, then open **Browse track catalog…**. The menu shows compatible parts for that free endpoint. Select the new part’s connector and choose **Attach to selected connector**. A single Undo removes the addition and its joint. **Clear track selection** restores browsing across scales. Read-only inspection also supports connector filtering.

The workspace frames the entire trackbed, including track extending past the drawn board. Press **F** to fit the whole layout after zooming or panning. Select **Show grid** below the canvas for faint square guides anchored at the layout origin. The lower-left label gives the distance between lines in the selected units. The preference survives restart.

Choose a category beside the **Catalog list** table. **Switches** and **Curved switches** have separate tabs. **All tracks** clears the category and retains the browsing filters. In **Type grid**, open a category, a track system when several match, and a named family when available. **Back** returns keyboard focus to the tile that opened the page. **Home** returns to categories.

Drag from either the **Catalog list** or the **Type grid**. During a drag, the new track’s selected connector follows the pointer. A square marks the proposed target, and the outline shows the pose that release will commit. At a turnout, point to the desired exit. Both squares appear when the final piece can close a loop. **Escape** or release outside the canvas cancels. For click placement, select an article, choose **Place on canvas…**, then click its center. For a turnout with a paired article, press **H** during the drag to preview the opposite hand. Press it again to return to the first article. [Handed placement and connector choice](docs/handed-placement.md)

**Hold Shift to place without joining.** Hold it while the pointer is stationary to release a snapped outline, or release Shift before dropping to restore the preview. For a series of free placements, turn off **Snap to connectors** below the canvas. With keyboard focus on the toggle, press **Space**. Re-enabling snapping applies to the next drag. Dragging an existing open connector moves its whole connected group. **Snap and join** in the editor remains available for an explicit connection.

**Edit → Preferences… → Layout** offers Low, Standard and High capture distances of 6, 14 and 26 logical pixels. Equal distances resolve by placed part ID, then connector index. The same panel offers automatic grid spacing or separate fixed metric and imperial square sizes. The grid is a visual guide. Capture distance and the limits for warnings on Save and Export are independent settings.

![Two proposed joints where the twelfth PIKO R3 curve closes the loop](docs/images/loop-preview.png)

**View → Geometry checks…** locates track outside the board, intrusions into openings, duplicate placements, abutting free ends and S-curves. Ignore an unchanged finding for the layout session or enter a minimum flex radius and fixed accessory dimensions under **Precision settings…**. The **File** menu exports the whole plan as a PNG or a full-size A4 PDF with numbered tiles. [Geometry checks and PNG controls](docs/plan-inspection.md) · [Precision checks](docs/precision-checks.md) · [Print and assemble a template](docs/tiled-template.md)

**View → Offline reference collections…** includes a starting layout with a room, framing cut list, equipment references and a two-feeder wiring example. [Offline reference collections](docs/offline-references.md)

**Edit → Preferences… → Catalog** sets the startup scale and preferred view. A fresh profile opens at **Any scale** and includes every system. Uncheck a brand to omit all its systems or expand it to omit individual systems. Quick placement, the list and the grid use the same exclusions. Opening a saved plan still resolves its track from the full catalog. Changing the scale in the browser affects the current session.

## Choose the interface appearance

Open **Edit → Preferences… → Appearance** and choose **System**, **Light**, or **Dark**. System is the default for new profiles and existing profiles without a saved theme. It follows GNOME appearance changes while a plan is open. Light and Dark apply immediately and persist after restart. Select System again to resume following the desktop.

The theme covers menus, dialogs, catalog thumbnails, placement previews, joint markers, and the elevation chart. Switching themes preserves the open plan, selection, zoom, and Undo/Redo history. Exported plan PNGs retain their white background. [Appearance control](docs/images/appearance-preferences.png)

| Light | Dark |
| --- | --- |
| ![Garden overpass with its grid, selected connector, and elevation profile in Light](docs/images/appearance-light.png) | ![The same garden overpass, selection, and elevation profile in Dark](docs/images/appearance-dark.png) |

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

1. Use the initial blank board, or choose **File → New layout…** for a named board. For an inspected file, choose **File → Create editable local copy**. For a reopened library entry, choose **Edit → Edit library plan**.
2. Drag a catalog row or tile onto the board, or select **Place on canvas…** and click the desired center. Click a track to see its connector indices. Drag it or enter X, Y and rotation and click **Apply pose**. Its connected group moves with it.
3. Select the moving connector and the fixed part and connector, then click **Snap and join**. **Disconnect** releases the selected connector. **Edit boundary…** accepts one ordered coordinate pair per line in the selected unit. **View → Parts list** shows required, owned and missing counts by definition and the total number placed.
4. Use **Edit → Undo** (Ctrl+Z) and **Redo** to step through canvas selections and edits in order. A selection leaves the plan clean. A drop and its automatic selection share one step. Reopening starts a fresh history. A title asterisk marks unsaved changes. **File → Save to library** commits them. **File → Save native copy as…** writes a portable plan. **Export .trackapp as…** exchanges sectional layouts with v3 readers. **File → Recover original to file…** retrieves the exact original import, or the first save of a newly created layout.

In the development checkout, **View → Measure track…** measures a route in an open or editable layout. Choose the first part and its direction, then **Add section**. At a turnout, choose the exit for the route. **Along track** follows the rail centerline. **Straight-line** measures between the same two endpoints. **Remove last** backs up one section. In an editable plan, **Pin along track** and **Pin straight-line** keep the chosen measurements on the canvas. Closing the dialog discards the unpinned draft. Add a connector label with **Edit → Track labels and pins…**, or scale a local image against a known distance with **Edit → Trace reference image…**. Save the native plan to carry the anchors and image with it. [Labels, measurements and tracing controls](docs/editor-annotations.md)

If a recorded joint blocks a library save or export, **Locate joint** frames the two ends. The **A** ring and **B** square identify the connectors named in the message, even when they overlap. Select the moving part and connector in the layout editor, choose **Disconnect**, select the fixed part and connector, and choose **Snap and join**. Retry the original Save or Export.

**Edit → Preferences… → Layout** sets the maximum joint gap in millimeters or inches and the maximum heading error in degrees. The defaults are **0.0001 mm** and **0.000001°**. A recorded joint blocks a library save, native copy or .trackapp export when a measured discrepancy exceeds its limit. Matching the limit passes that check. Changing the display unit preserves the physical gap setting. **Restore default joint limits** restores both thresholds.

![Layout Preferences showing metric and imperial square sizes, snap sensitivity and separate joint warning limits](docs/images/grid-preferences.png)

### Design a board and route

In the development checkout, **Edit → Shape board…** fits a board around the trackbeds and adds measured openings. **Draw flex track…** creates a straight, circular arc or freehand section. **Close track gap…** previews an indexed connection using sectional pieces or flex. In **View → Elevation workshop**, use **Design helix…** to lay out repeated turns and check the clearance between decks. Save these designs to the library or a native `.trackplan` file. [Construction controls and measurements](docs/construction-workshop.md) · [Two-turn helix with a board opening](docs/examples/helix-board.trackplan)

### Select and lock a strand

Click a section and choose **Edit → Select strand**. QTrack follows the joined rails up to a turnout or open end. A blue outline shows the selected sections and a square marks each joint to track outside the selection. **Lock selected track** protects their poses, including when another section would pull them through a joint. A padlock marks each protected section. Copying a locked strand creates a movable copy. Choose **Unlock selected track** before moving or deleting the original. **Delete selected track** also removes its incident joints. Undo restores the sections, joints and selection.

![Two locked straights outlined in blue with a square at the turnout boundary and two locks shown in the editor](docs/images/strand-lock.png)

Use **Library** to search, filter, sort, duplicate, trash or restore a saved project. **Help → Guided practice** (F1) opens optional offline exercises for an oval, station and siding. [Library and practice guide](docs/projects-and-practice.md)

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

## Check a layout against its trains

Open **View → Train workshop…** to compare a train with a siding, sectional or flex curve, bridge or platform. Preview a siding extension, or choose turnout positions and shunt a locomotive and cars on the plan. Native saves retain the roster. [Switching exercise, controls and examples](docs/train-workshop.md)

## Plan an incline or overpass

Open the [Garden overpass example](docs/examples/garden-overpass.trackplan) and choose **View → Elevation workshop**. In an editable plan, use **Add profile…** to select a connected route and enter its starting and ending railhead heights. Use **Add structure…** to place a riser, pier, platform or bridge. The side profile and plan update together. **Save to library** and **Save native copy as…** preserve the vertical design. [Elevation controls, grade calculation and clearances](docs/elevation-workshop.md)

## Verification and documentation

[QTrack CI](.github/workflows/ci.yml) runs on pushes and pull requests. One job checks the editable catalog records against the packaged catalogs. Two regression jobs run the portable and Qt tests offscreen, once with SQLite and once with the JSON file backend. The [installed GNOME checks](tools/gnome/verify_installed.sh) exercise the desktop session and trace socket use separately.

The 0.8.0 → QTrack 0.8.1 upgrade passed on GNOME 50.1 with Qt 6.12.0 on Wayland. Each catalog backend reopened the same nine-part plan with all three joints after the source copy was moved. Both launches displayed **Atlas and Kato junction — QTrack** and recorded zero IP socket attempts or listeners. To repeat the [installed upgrade check](tools/gnome/verify_installed.sh), place both bundles in `dist/` and run `bash tools/gnome/verify_installed.sh qtrack`. Build the current bundle with `.venv/bin/python tools/package/build.py 0.8.1` in the [pinned Ubuntu build environment](docs/phase-4-review.md#build-and-reproduce).

The working catalog has 955 planning definitions across 44 system records. The [Atlas No. 5 branch and current catalog evidence](docs/catalog-qualification.md) cover the latest 19 additions. The [Phase 6 catalog review](docs/phase-6-catalog.md) documents the 26 additions in sectional-14. The [manufacturer review](docs/manufacturer-track-review.md) lists verified additions and open geometry questions. The [Source catalog review](docs/source-catalog-review.md) covers the source systems and features reserved for later phases. Edit [track systems in YAML](catalog/systems.yaml) and [section dimensions in TOML](catalog/parts). See the [manufacturer cross-check, circuit rules and installed verification](docs/sectional-track-crosscheck.md) and the [Qt and editable catalog maintenance guide](docs/qt-and-catalog-review.md).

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
| [QTrack roadmap](ROADMAP.md) | Open qualification, catalog evidence and deferred milestones |
| [Future goals and implementation estimates](docs/future-goals.md) | Feature proposals, current coverage, difficulty and work required |

## Connect a checkout to GitHub

For a local project without Git history, run `git init -b main` from the project root. For a checkout without an `origin`, replace `OWNER/REPOSITORY` with the intended GitHub repository and run the following commands.

```sh
git remote add origin https://github.com/OWNER/REPOSITORY.git
git remote -v
git status --short --untracked-files=all
```

Review the listed files before staging a first commit. The [ignore rules](.gitignore) exclude private layouts, plan libraries, bundles and local verification traces. The two public test exports, garden example and packaged catalog are included. The [Git attributes](.gitattributes) preserve fixture bytes and identify binary assets.
