# QTrack roadmap

QTrack is an offline Qt layout planner for Ubuntu GNOME. The first milestone would let a planner measure a siding and, if a misaligned joint blocks a save or export, select the error to see both track ends on the plan. [QTrack feature inventory and estimates](docs/future-goals.md)

## Starting point

The QTrack 0.8.1 release browses 88 sectional definitions across ten system records (including separate AC and DC records for Lionel FasTrack), filters compatible connectors, places and joins track, moves connected groups, counts parts and edits a polygonal board. It saves plans locally, preserves imported originals and supports undo and redo during editing. Its elevation workshop calculates constant-grade routes, sizes supports and checks vertical clearance at transverse bridge crossings. Existing fixtures verify 2D v3 exchange for specific sectional layouts. [Desktop guide](README.md) · [Exchange coverage](docs/files-and-data.md) · [Elevation scope and measurements](docs/elevation-workshop.md)

The working catalog contains 904 definitions in 42 system records. The first manufacturer review qualified 350 deferred PikePlanner records. The turnout reviews qualified another 184, including 88 from the original lead review and 18 from the 24 records identified by the article review. Of the 498 records still held, 128 are turnouts. [Turnout drawings and outstanding measurements](docs/pikeplanner-turnouts.md) · [System inventory](docs/pikeplanner-review.md#system-index) · [Manufacturer review](docs/pikeplanner-manufacturer-review.md)

## Release candidate version check

Before building each release candidate, compare all changes included in the candidate with the last distributed QTrack release. Apply the patch, minor, and major criteria to decide whether the planned release version still fits or needs a different bump. For a changed candidate targeting the same release, increment the candidate suffix if the previous candidate was distributed. Record the baseline, selected version, and reason in the candidate release notes. [QTrack versioning policy](VERSIONING.md)

## Proposed order

Each milestone has a user-visible result and a check for completion. Difficulty rates the additional QTrack work. The linked inventory gives the estimate and implementation needs for each feature within a milestone. The order is a planning recommendation, with no release dates or implementation commitments.

| Milestone | Outcome and difficulty | Work required | Completion check |
| --- | --- | --- | --- |
| 1. Measure track and locate a joint that blocks saving or exporting | Measure a siding. If a misaligned joint blocks a save or export, select the error to bring both track ends into view and highlight them. **Medium**. | Use rail paths for route length and endpoint coordinates for straight-line distance. Pass both connector identities from the existing validation error to the canvas. Joint inspection runs only on save or export. [Editing goals](docs/future-goals.md#editing-and-projects) · [Joint error behavior](docs/future-goals.md#milestone-1-joint-inspection) | Verify route length and straight-line distance on a known layout. Exercise a blocked save and a blocked export. In each case, select the error, verify both ends are highlighted, reconnect them and retry successfully. |
| 2. Lay and reuse sectional track faster | Drag to join compatible ends, reuse a selection, expand one catalog and subtract owned parts from the shopping list. **Medium** for existing geometry types. | Reuse connector filters and undo, remap IDs on paste, validate manufacturer dimensions for one system and key stock counts by qualified part ID. [Editing goals](docs/future-goals.md#editing-and-projects) · [Track geometry](docs/future-goals.md#track-systems-and-geometry) · [Parts inventory](docs/future-goals.md#parts-inventory) | Attach near two plausible ends, undo the chosen join, paste a turnout with its internal joints intact and verify the shortage for a part shared by two plans against one inventory. |
| 3. Design a buildable board and route | Shape the board around track, draw flex, close gaps and design ramps and helixes. **High**, driven by geometry and persistence. | Add the shape and route representations before assistants that consume them. Extend the existing elevation workshop and use measured envelopes for clearance. [Track geometry](docs/future-goals.md#track-systems-and-geometry) · [Boards and elevations](docs/future-goals.md#boards-and-elevations) | Reopen a plan with a board opening, flex curve and stacked route. Verify end tangents, rise per turn and overhead clearance. An impossible connection must leave the original layout usable. |
| 4. Check a layout against the trains that will use it | Check rolling stock against sidings, curves and structures, preview repairs, and try a shunting move in 2D. **High**. | Introduce train profiles and turnout state, then add route-aware checks and reversible repairs. [Plan checks](docs/future-goals.md#plan-checks) · [Operations](docs/future-goals.md#operations-and-visualization) | A long train flags a siding that fits a short train. Preview and undo a repair, then verify that the train follows the selected turnout branch. |
| 5. Import layouts from other programs | Open layouts from one additional format at a time. **Medium** for sectional XTrackCAD layouts, **High** for broader coverage. | Start with an XTrackCAD turnout and adjoining tracks. Map source articles and coordinates to QTrack geometry, then qualify each additional format separately. [Import goals](docs/future-goals.md#opening-plans-from-other-programs) | Compare the imported turnout and adjoining endpoints with the source layout and account for each unsupported record in the import preview. |

## Track catalog browsing and placement

The **Catalog list** uses vertical category tabs immediately to the left of the track table. During layout editing, the **Type grid** displays square track tiles beside the canvas so several tracks can be dragged onto the layout in succession.

### Catalog list with vertical category tabs

Place a single vertical column of category tabs immediately to the left of the catalog results, with the first tab aligned to the table header. Give each tab a large icon above a smaller label and highlight the active tab. The proposed order is **All tracks**, **Straight**, **Curved**, **Switches**, **Curved switches**, **Intersections**, and **Accessories**. Keep **Curved switches** as a separate category for curved turnouts.

![Proposed catalog layout with Curved selected in the left column and matching PIKO G-Track parts listed to the right](docs/images/catalog-category-tabs-proposal.png)

Reuse the catalog browser’s existing category buttons and track drawings for the **Catalog list** column. The **Type grid** presents the same categories as square tiles on its home page. Switching views preserves the selected category. **All tracks** clears only the category filter, preserving the scale, circuit, track system, search text and any connector compatibility constraints.

**Completion check.** Select PIKO G-Track and compare **Switches** with **Curved switches**. Verify that curved turnouts appear only under **Curved switches** when filtering by switch type. Change from list to grid and confirm that the same product numbers are available. Enter a search term, select **All tracks**, and verify that the remaining filters still apply.

### Type grid browsing and repeated placement

Fill the grid with square tiles showing a large track drawing above a short label. Selecting a category opens its families in the same pane. When several track systems match, show system tiles before their families so that designations such as R3 identify a family within one system. Skip the family level for tracks without a named family. Individual track tiles show the distinguishing dimension or name and the manufacturer’s part number.

![Three successive views of the same grid showing the Curved category, PIKO radius families and the two individual R3 curves](docs/images/catalog-grid-drilldown-proposal.png)

Keep a small back-arrow button and a house button at the top left of every grid page, beside the current catalog path. Use subtle borders, visible keyboard focus and descriptive tooltips. **Back** moves up one level and restores focus to the tile used to enter it. **Home** returns to the category tiles. Both retain the scale, circuit, track system, search text and connector compatibility constraints.

During editing, keep the **grid visible beside the layout canvas**. Selecting an individual track enables **Place on canvas…** for click-to-place. Dragging a track tile onto the canvas shows a track outline at the pointer. A successful drop adds one copy at the drop position as one undoable edit. Keep the current family, scroll position and tile selection after each drop so the same part or its neighbor can be dragged immediately. Category and family tiles open their contents. Escape cancels an in-progress drag.

![Side-by-side placement mockup showing the R3 grid on the left and the canvas with two placed curves and a third curve under the pointer on the right](docs/images/catalog-grid-placement-proposal.svg)

**Completion check.** In an editable PIKO G-Track layout, select **Curved** from the vertical tabs beside the List table. Switch to **Type grid**, verify that **Curved** is still selected, and open the **R3** family. Drag the 30° curve (35213) onto the canvas twice, then drag the neighboring 7.5° curve (35214) once. Verify that the grid stays open on R3 beside the canvas before, during and after all three drops. Undo the last drop and verify that the two earlier pieces remain. Cancel another drag with Escape and confirm the part count stays at two. Exercise click-to-place, then verify that Back returns to the radius families with R3 focused and Home returns to the category tiles with the current filters intact.

## Preferences and interface appearance

Add a **Preferences** page accessible from QTrack’s main menu. Group application-wide settings into **Appearance**, **Layout**, and **Catalog**. [Preferences implementation plan](docs/superpowers/plans/2026-11-27-preferences-and-interface-appearance.md)

| Section | Setting | Behavior |
| --- | --- | --- |
| Appearance | **Theme** | Offer **System**, **Light**, and **Dark**. Default to **System** and follow the operating system’s appearance while QTrack is open, including scheduled switches. Manual choices apply immediately and persist across restarts. |
| Layout | **Measurement units** | Choose millimeters, centimeters, meters, inches, or feet. Apply the choice immediately across the catalog, layout editor, and elevation workshop. |
| Layout | **Show layout grid** | Show or hide the measurement grid on the layout canvas. |
| Catalog | **Preferred catalog view** | Choose **Catalog list** or **Type grid** as the view QTrack opens with. |
| Catalog | **Default catalog scale** | Default to **Any scale**. Choose a specific startup scale in Preferences. The catalog’s scale picker remains available for the current browsing session. |
| Catalog | **Included brands and track systems** | Include all brands and track systems by default. In Preferences, group track systems by brand or manufacturer. Provide a checkbox for each group and each individual system so users can include or omit a whole brand or selected systems. |

Save the default scale and included systems in Preferences. Apply both choices when opening the catalog at startup. The catalog’s browsing filters can narrow those results for the current session. Use the full catalog to resolve parts when opening saved layouts.

Preserve existing saved choices for measurement units, grid visibility, and catalog view. Keep Preferences synchronized with the toolbar units selector, grid checkbox, and catalog tabs. Apply the theme across the entire interface, including Preferences, dialogs, the layout canvas, and the elevation workshop. Keep text, track geometry, grid lines, selection highlights, and warnings legible in both themes.

**Completion check.** Verify that a fresh profile opens with **Any scale** and all brands and systems included. In Preferences, choose a startup scale, omit a whole brand, and omit one system from another brand. Restart and verify that all three choices apply. Change the scale while browsing and confirm that the configured startup scale returns on the next launch. Reopen a saved layout containing an omitted part and verify that it still displays correctly. Confirm that units, grid visibility, and catalog view stay synchronized and survive restart, and that **System**, **Light**, and **Dark** apply throughout the interface.

## Phase 6. Offline reference collections

Build on the inventory, construction and operating features in milestones 2–4. This proposed phase covers reference data that the existing sectional catalog and saved-layout library cannot represent. The first deliverable is a local pack and inventory reference. Later collections can be qualified independently. [Source locations, available fields and examples](docs/pikeplanner-review.md#data-for-future-phases)

| Collection | Deliverable and completion check |
| --- | --- |
| Retail packs, owned stock and phase costs | Enter supplier, date, currency, pack contents and stock by part. Reconcile requirements for two phases, including both lengths supplied in TOMIX 1099 and spares carried forward. |
| Starting layouts and T-TRAK modules | Index footprint, access requirements, bill of materials and mating tracks. Generate a Kato module from local records, reopen it and verify both track ends against the module dimensions. |
| Room, scenery and benchwork components | Record door swings, access envelopes, scaled footprints and stock sizes. Reopen a room, flag an obstructed aisle and reproduce its cut list. |
| Equipment profiles and planning rules | Record rolling-stock dimensions, measured operating limits, units and sources. Compare two trains on the same route and identify which limit produced a warning. |
| Wiring components | Model rail gaps, feeders, blocks or districts and reversing sections. Reopen a small wired layout and verify its circuit boundaries independently of geometric joins. |
| Fixed sections and legacy articles | Start with the 59 crossings, 58 curves and 50 article or length questions. Resolve both through lengths and the intersection position on Hornby R614/R615 and LGB 13100. Obtain center-rail drawings for the Atlas three-rail curves. Record each qualified article and production version. |
| Turnouts and compound routes | **128 of 312 turnout records remain open.** Measure bare leads and exits for 36, calibrate templates for 65, trace compound routes for 25, and identify the tooling on two Lionel 1122 records. The latest six lead holds are Life-Like Power-Loc N 7810/7811 and HO 21305/21306, and American Flyer R20 command 6-47940/6-47941. Record each verified route in the ledger and reopen joined layouts across SQLite and JSON. The 79 earlier parallel or compound records have their own ledger disposition. [Turnout work by blocker and article](docs/pikeplanner-turnouts.md#remaining-work) · [Open questions on placeable parts](docs/pikeplanner-turnouts.md#evidence-gaps-on-placeable-parts) · [24-article measurements](docs/pikeplanner-article-leads.md) |
| Track that needs a different end or operating model | Review 44 Märklin center-stud records, 33 terminating routes, 14 cant/transition records, 13 interface or circuit cases, 10 variable geometries, six pack or host-track cases and four turntable interfaces. Specify the required end states, pack contents or moving geometry for each group before implementation. [Qualification criteria](docs/pikeplanner-manufacturer-review.md#remaining-work) · [Article ledger](docs/evidence/pikeplanner-catalog.csv) |

## Native desktop releases

Native Windows, macOS and ARM64 Linux releases are requested future targets. Portability work can start from the current editor independently of the feature milestones. The shared Python model, Qt Widgets UI, packaged catalogs and local file formats already provide the common application. The present builder selects Linux shared objects and enforces Ubuntu 26.04 x86_64. The installer relies on XDG directories, POSIX file locks and symbolic links. Each port needs a target-native runtime and an installation lifecycle suited to its OS. [Current builder](tools/package/build.py) · [Current installer](tools/package/manage.py) · [Existing portability notes](docs/offline-implementation.md#portability)

| Native target | Difficulty and work required | Acceptance on target |
| --- | --- | --- |
| Ubuntu 26.04 Linux amd64 (x86_64), GNOME Wayland | **Low for routine release qualification.** QTrack 0.8.1 already has a verified local bundle. Maintain the pinned bundle, checksums, desktop launcher and upgrade path as shared features and dependencies evolve. [Installed QTrack upgrade results](README.md#verification-and-documentation) | On Ubuntu 26.04 amd64, install and upgrade the bundle, reopen existing plans under SQLite and JSON, and repeat the installed GUI and socket-trace checks for each candidate. |
| Windows 10 and Windows 11, x86_64 | **High.** Build a native x64 executable and offline installer with Python, PySide6, the Windows Qt platform plugin and required DLLs. Use per-user application data and handle file locks during upgrade. Establish a Windows 10 baseline supported by the entire bundle. Qt lists Windows 10 1809+ for 6.12 and identifies 6.12 as its last series supporting Windows 10, so future dependency upgrades need a Windows 10 compatibility decision. [Qt 6.12 desktop platforms](https://doc.qt.io/qt-6.12/supported-platforms.html) | Install and launch on clean **Windows 10 x64 and Windows 11 x64 separately**. Exercise native file dialogs, a path containing spaces and non-ASCII characters, display scaling, upgrade and uninstall with the plan library preserved. |
| macOS, Apple silicon (arm64) | **High.** Package a Finder-launchable application with the Cocoa plugin, embedded runtime and catalogs. Prepare signing and notarization for public distribution. Supply arm64 builds of Python, Qt and each bundled native dependency. Set the minimum macOS version from the assembled bundle. [Qt platform matrix](https://doc.qt.io/qt-6.12/supported-platforms.html) · [Apple distribution guide](https://developer.apple.com/documentation/xcode/packaging-mac-software-for-distribution) | Launch the installed app from Finder offline on Apple silicon and confirm the executable and loaded libraries run natively. Check Retina rendering, standard shortcuts, file dialogs and library recovery after replacing the app. For public distribution, check Gatekeeper on a clean Mac. |
| Linux ARM64 (aarch64) | **Medium.** Reuse the Linux installation flow, supply ARM64 Python, Qt/PySide6 and Wayland libraries, and make architecture detection, manifests and filenames target-specific. Ubuntu GNOME Wayland is the proposed first desktop. Select the release after checking wheel availability and glibc compatibility. [Linux build inputs](tools/package/build.py) · [Qt ARM desktop reference](https://doc.qt.io/qt-6.12/supported-platforms.html) | Install on a real ARM64 desktop with networking disabled, launch from GNOME, check native architecture and exercise pan, zoom and the elevation workshop. Repeat the upgrade and offline socket checks used for amd64. |

For each port, open the same [mixed-track layout](tests/fixtures/mixed-junction.trackapp) and [garden overpass](docs/examples/garden-overpass.trackplan), edit and save locally, restart and reopen with both catalog backends. Exchange the saved files with the existing Ubuntu amd64 release and compare part IDs, joint endpoints, quantities, elevations and recovered source bytes. Record exact OS, CPU, runtime and install results before listing the target as supported.

## Longer-term decisions

Printing and related drawing exports are optional future work with no scheduled milestone. The backlog retains the PNG overview, full-size tiled template, schematic control panel, construction sheets and DXF cutting contours. [Deferred printing and drawing exports](docs/future-goals.md#deferred-printing-and-drawing-exports)

Synchronized 3D, terrain and cab driving would build on route, elevation and scenery data. Their main cost is keeping both views geometrically consistent on a large layout. Public galleries, live collaboration, device sync and retailer checkout introduce service, privacy and deployment decisions. Those proposals require explicit approval for any architectural or deployment change. Offline tasks such as local history, file export and manual inventory can proceed independently if selected. [Visualization goals](docs/future-goals.md#operations-and-visualization) · [Service and platform goals](docs/future-goals.md#services-and-platforms)

Additional candidates include local price-file import, more curved turnouts and electrical drawings. Electrical planning would first need a defined scope for polarity, insulated gaps and feeders. [Additional catalog and construction goals](docs/future-goals.md#additional-catalog-and-construction-goals)
