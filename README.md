# QTrack

[![QTrack CI](https://github.com/Usrnmna/QTrack/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Usrnmna/QTrack/actions/workflows/ci.yml)
[![Python 3.14.4](https://img.shields.io/badge/Python-3.14.4-3776AB)](.python-version)
[![Qt 6.12.0](https://img.shields.io/badge/Qt-6.12.0-2C7A36)](requirements.txt)
[![GPLv3](https://img.shields.io/badge/License-GPLv3-blue)](LICENSE)

QTrack is an offline layout planner for model railroaders on Ubuntu GNOME. Drop track onto a board, close a circuit, check whether a train fits its siding, and export a measured plan for the workbench. The Ubuntu bundle includes the Qt desktop application and both copies of the track catalog. Plans and personal inventory stay on the computer.

## Run on Ubuntu GNOME

The local **0.9.0-rc.2** candidate targets Ubuntu 26.04 amd64 and GNOME Wayland. From the directory containing the Debian package and its checksum, run the following commands.

```sh
sha256sum -c qtrack_0.9.0~rc.2_amd64.deb.sha256
sudo apt install ./qtrack_0.9.0~rc.2_amd64.deb
qtrack
```

QTrack also appears in Applications. An existing per-user desktop entry takes precedence over the system launcher. Use `/usr/bin/qtrack` to select the Debian installation directly. For an installation without administrator access, use the per-user zipapp. Both formats contain the same application and catalogs. [Installation and backup](docs/phase-4-review.md) · [Candidate checksums and verification](docs/releases/0.9.0-rc.2.md)

To run directly from a source checkout on the same Ubuntu target, create the pinned Python environment with the [build instructions](docs/phase-4-review.md#build-and-reproduce) and run `.venv/bin/python -m qtrack` from the repository root.

A fresh library opens an editable **Untitled layout**. Drag a catalog row onto the board. Drag a second section near a free connector and release when the outline aligns. **Ctrl+Z** removes the last drop and its joint. Save to the library to keep the layout. **Help → Guided practice** offers an oval, station and siding to try. [Practice and library controls](docs/projects-and-practice.md)

![First placement on the blank board with the next straight aligned at an open connector](docs/images/first-drag.png)

## Browse track and choose units

The catalog has **982 definitions in 44 systems**, spanning G, HO, N, O, OO, S, TT, Z and wooden toy track. Filter by scale, circuit, system, category or article number. Switch between **Catalog list** and **Type grid** to explore the same selection. In the grid, **Back** returns to the tile that opened the page and **Home** returns to the categories. SQLite is the default catalog. The status bar identifies the active backend. Set `TRACKPLANNER_CATALOG=file` before launch to use JSON. [Article coverage and dimensional evidence](docs/catalog-qualification-sectional-19.md) · [Catalog and file formats](docs/files-and-data.md#native-compatibility)

To place sections close together with an open gap, hold **Shift** while dropping. **H** previews the opposite hand of a paired turnout and **Escape** cancels a drag. **Snap to connectors** toggles magnetic placement. **Edit → Preferences…** offers startup scale, brand or system exclusions, snap sensitivity and metric or imperial grid spacing. Saved plans still resolve their track when a catalog filter hides an article. [Handed placement](docs/handed-placement.md)

**Units** selects millimeters, centimeters, meters, inches or feet. Inch readouts round to a standard ruler fraction down to 1/64 in. For example, 62 mm displays as ≈2 7/16 in. Fields accept entries such as `3/8 in` or `1 ft 6 in`. Calculations, plan data and joint checks retain their precision.

## Edit a layout

Open a file with **Ctrl+O** to inspect it. Choose **File → Create editable local copy** to make changes, or **Edit → Edit library plan** for a saved library entry. Dragging an attached section moves its connected group. **Snap and join** uses the chosen connector at each end. **Disconnect** frees the selected connector.

**Ctrl+Z** and **Redo** step through selections and edits during the session. **Save to library** preserves the working revision. **Save native copy as…** writes a portable `.trackplan`, including construction geometry, annotations, tracing and roster. **Export .trackapp as…** writes compatible sectional layouts for version 3 readers. QTrack identifies native-only features before export. The library retains the original imported bytes for recovery. [Storage and exchange](docs/files-and-data.md#native-editing-and-exchange)

### Measure a complete circuit

Open the [Hornby TT:120 oval](tests/fixtures/hornby-tt-oval.trackplan) and choose **View → Measure track…**. Follow the two 166 mm TT8002 straights and twelve TT8003 curves around one lap. The 14 indexed joints close the circuit. The centerline measures **2009.61 mm** and the start and finish coincide to numerical precision. At a turnout, the same tool lets the user choose which exit to measure. [Atlas turnout and reverse-curve example](docs/catalog-qualification.md#no-5-branch-fixture)

| Closed oval | One lap in Measure track |
| --- | --- |
| ![Hornby TT oval in the candidate with 14 sections and all 14 joints connected](docs/images/hornby-circuit.png) | ![Directed route list showing 2009.61 mm along the track and less than a trillionth of a millimeter between ends](docs/images/hornby-circuit-reading.png) |

If a joint blocks Save or Export, choose **Locate joint**. The A ring and B square mark both connectors even when they coincide. Disconnect, select the mating ends, snap them back together, and retry. **Preferences → Layout** sets separate gap and heading tolerances, initially 0.0001 mm and 0.000001°. [Joint inspection checks](docs/completed-workflows.md#milestone-1-measure-track-and-locate-a-failed-joint)

### Select and lock a strand

Click a section and choose **Edit → Select strand** to follow its joined rails to a turnout or open end. **Lock selected track** protects the selected poses. Add connector labels or pin route measurements to the board. For work from a survey, calibrate a local tracing image against a known distance and save it with the native plan. [Selection, pins and tracing](docs/editor-annotations.md)

### Copy connected track

Use **Ctrl+C** to choose sections, then **Ctrl+V** and click where the group should go. The copy retains relative poses, internal joints and complete elevation profiles with their structures. Paste assigns fresh IDs in the same or another editable plan. One Undo removes the pasted group.

### Count stock and shortages

Open **View → Personal track inventory…** to update owned quantities. **View → Parts list** compares each plan's requirements with the inventory shared across the local library. Five required straights and three owned leave two missing. [Inventory example](docs/images/owned-stock.png)

## Check a layout against its trains

Open the [switching yard](docs/examples/switching-yard.trackplan) and choose **View → Train workshop…**. The 300 mm freight is **46 mm short** of fitting the 254 mm siding. Preview one extra 127 mm straight to see the proposed joint and **81 mm spare**. Apply the extension to an editable copy, or switch to **Shunting** to move a locomotive and leave a car on the siding. [Train checks, repair and shunting exercise](docs/train-workshop.md)

| Locate the short siding | Preview the extra straight |
| --- | --- |
| ![Train workshop locating the long freight's 46 mm shortfall in the switching yard](docs/images/train-siding.png) | ![Extension preview highlighting S-127 and the improvement to 81 mm spare](docs/images/train-extension.png) |

## Plan an incline or overpass

Open the [garden overpass](docs/examples/garden-overpass.trackplan) in **View → Elevation workshop**. Assign railhead heights along a connected route and add risers, decks and piers. The train workshop can compare available clearance with vehicle height. In the pictured scenario the 95 mm freight needs another 5 mm beneath the bridge. [Grades and clearances](docs/elevation-workshop.md)

![Train workshop locating the bridge with 90 mm available for a 95 mm train](docs/images/train-overpass.png)

Use **Edit → Shape board…** to fit a contour or add measured openings. Draw straight, circular or freehand flex, preview a gap closure, or design a helix with grade and deck clearances. **View → Geometry checks…** locates track beyond the board, duplicate placements, unjoined ends and reverse curves. Export the whole plan as PNG or a full-size tiled A4 template. Print at 100% and check the calibration bars. Physical verification of the example's two-sheet seam is pending. [Construction tools](docs/construction-workshop.md) · [Precision checks](docs/precision-checks.md) · [A4 sample and assembly](docs/tiled-template.md)

## Choose the interface appearance

**Edit → Preferences… → Appearance** offers System, Light and Dark. System follows GNOME while the plan is open. Explicit themes persist across restart. The canvas, thumbnails and elevation chart change together. [Light](docs/images/appearance-light.png) · [Dark](docs/images/appearance-dark.png)

## Verification and documentation

| Resource | Use it for |
| --- | --- |
| [Local candidate notes](docs/releases/0.9.0-rc.2.md) | Release changes, reproducible artifact identity and qualification status |
| [Completed workflows](docs/completed-workflows.md) | Verified examples, fixtures and measurements |
| [Roadmap](ROADMAP.md) | Remaining catalog, physical and installed checks |
| [Offline reference collections](docs/offline-references.md) | Room measurements, framing cuts and wiring examples |
| [Catalog maintenance](docs/qt-and-catalog-review.md) | Edit the YAML/TOML records and regenerate both backends |
| [CI workflow](.github/workflows/ci.yml) | Catalog parity, authoring tests and independent SQLite/JSON regression suites |
