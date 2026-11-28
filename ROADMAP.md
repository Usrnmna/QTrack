# QTrack roadmap

QTrack is an offline Qt layout planner for Ubuntu GNOME. The first milestone lets a planner measure a siding and, if a misaligned joint blocks a save or export, select the error to see both track ends on the plan. [QTrack feature inventory and estimates](docs/future-goals.md)

## Starting point

The QTrack 0.8.1 release browses 88 sectional definitions across ten system records (including separate AC and DC records for Lionel FasTrack), filters compatible connectors, places and joins track, moves connected groups, counts parts and edits a polygonal board. It saves plans locally, preserves imported originals and supports undo and redo during editing. Its elevation workshop calculates constant-grade routes, sizes supports and checks vertical clearance at transverse bridge crossings. Existing fixtures verify 2D v3 exchange for specific sectional layouts. [Desktop guide](README.md) · [Exchange coverage](docs/files-and-data.md) · [Elevation scope and measurements](docs/elevation-workshop.md)

The working catalog contains 906 definitions in 42 system records. The first manufacturer review qualified 350 deferred source records. The turnout reviews qualified another 184, including 88 from the original lead review and 18 from the 24 records identified by the article review. Of the 498 records still held, 128 are turnouts. [Turnout drawings and outstanding measurements](docs/turnout-drawing-review.md) · [System inventory](docs/source-catalog-review.md#system-index) · [Manufacturer review](docs/manufacturer-track-review.md)

## Release candidate version check

Before building each release candidate, compare all changes included in the candidate with the last distributed QTrack release. Apply the patch, minor, and major criteria to decide whether the planned release version still fits or needs a different bump. For a changed candidate targeting the same release, increment the candidate suffix if the previous candidate was distributed. Record the baseline, selected version, and reason in the candidate release notes. [QTrack versioning policy](VERSIONING.md)

## Proposed order

The milestones describe user-visible outcomes and their completion checks. Difficulty rates the additional QTrack work. The proposed sequence has no release dates or implementation commitments. [Feature inventory and estimates](docs/future-goals.md)

Start with milestone 1. Prepare the milestone 5 XTrackCAD fixture and begin Phase 6 catalog evidence work while early checks run. Coordinate Preferences with milestone 2 placement and start the milestone 3 stacked-route feasibility check before building its design tools. The first milestone 4 sectional checks and the first milestone 5 sectional import can use existing track geometry. [Preferences sequence](#preferences-and-interface-appearance) · [Phase 6 prerequisites](#phase-6-offline-reference-collections)

### Verification cadence

- Run the affected tests during development. Before integrating a feature, run the full SQLite and JSON offscreen suites concurrently in separate processes against the same stable checkout. Run catalog validation for catalog changes. The existing CI jobs cover the catalog and both backends. [Catalog and test commands](docs/qt-and-catalog-review.md#edit-a-catalog-record) · [CI workflow](.github/workflows/ci.yml)
- Start dependent work once its prerequisite check passes. While a longer check runs, prepare fixtures, resolve catalog evidence or work from a separate checkout so the tested inputs stay stable. For example, prepare the sectional XTrackCAD sample during milestone 1 and the TOMIX 1099 fixture during stock development.
- Use the installed GNOME session to qualify the frozen release candidate. Prepare the verification driver and artifacts for the actual candidate and last distributed version before the session. Verify the upgrade, reopen plans with both backends, and run the installed GUI and socket-trace checks. [Installed verification driver](tools/gnome/verify_installed.sh) · [Version check](#release-candidate-version-check)

### Milestone 1. Measure track and locate a joint that blocks saving or exporting

**Medium.** Measure a siding and select a save or export error to highlight both ends of a misaligned joint. The measurement and joint inspection can be verified independently. [Editing goals](docs/future-goals.md#editing-and-projects) · [Joint error behavior](docs/future-goals.md#milestone-1-joint-inspection)

#### Milestone 1 implementation plan

The development checkout implements both features. [Focused acceptance tests](tests/test_track_inspection.py) · [Desktop controls](README.md#edit-a-layout)

The **View → Measure track…** dialog shows both distances for the endpoints of one chosen route. When a save or export fails on a recorded joint, a keyboard-accessible **Locate joint** action frames and marks both connectors. The planner can then use the existing editor controls to reconnect them and retry.

##### Test fixtures

Use Atlas N Code 80 parts. World coordinates are in meters and rotations are in degrees. Connector references use the form `part ID[index]`. [Catalog dimensions](catalog/parts/n-atlas-c80.toml)

| Fixture | Construction | Expected result |
| --- | --- | --- |
| Curved siding | Place a `T-4L` as part 1. Attach connector 0 of a `C-248-30` curve, part 2, to turnout connector 2. Attach connector 1 of an `S-127` straight, part 3, to curve connector 1. Add an approach `S-127` as part 4 by attaching its connector 0 to turnout connector 0. Measure from `2[0]` through `2[1]` and `3[1]` to `3[0]`. | **256.669237 mm** along the rail centerline and **253.009909 mm** straight-line. Derive the expected values independently from a 247.65 mm radius, a 30° arc, and a 127 mm tangent straight. The approach offers both turnout paths. |
| Positional gap | Record joint `1[0] ↔ 2[1]` between two `S-127` straights. Place part 1 at `(0, 0)`, 0°, and part 2 at `(0.127, 0.002)`, 0°. | The connectors have a **2 mm** sideways gap and correct opposing headings. Use this fixture for blocked **Save to library**. |
| Heading error | Use the same joint and part 1 pose. Place part 2 at `(0.12699032864243084, 0.001108227808767503)`, rotated 1°. | The connectors coincide at `(0.0635, 0)`. The outward headings differ from opposition by **1°**. Use this fixture for blocked **Export**. |
| Both errors and open-end control | Add 0.002 m to part 2’s Y coordinate in the heading fixture. For the open-end control, omit the joint and retain the poses. | The combined case reports **2 mm** and **1°** for the same joint. The open-end control saves and exports successfully. |

Write the malformed fixtures directly as version 3 JSON in temporary test directories and load them through the normal importer. The editor aligns ends when joining, and the serializer rejects misaligned snapshots. Add an unrelated third straight at `(0, 0.20)` to each malformed fixture. Move it to `(0.02, 0.20)` after import to enable the normal Save action and verify that the edit leaves the recorded joint intact. The current SQLite and JSON catalogs reproduce the fixture measurements and support disconnecting and reconnecting the test pair. [Joint importer](trackplanner/importer.py) · [Editor join commands](trackplanner/editing.py)

##### 1. Implement route measurement

- Add a portable calculation for a nonempty sequence of directed rail legs. Sum their terminal stations in meters for **Along track**. Compute the distance between the first and last connectors in world coordinates for **Straight-line**. Reuse the existing directed paths and continuation rules. [Route helpers](trackplanner/elevation.py)
- Expose the dialog for read-only and editable layouts. Let the user add a directed first section, choose a connected continuation or turnout branch, and remove the last section. Prompt for a first section when the route is empty. Stop offering continuations at an open end. Format both readings with the existing units selector. Keep the draft in the dialog so measuring leaves the layout, undo history, and saved revision intact. [Existing route picker](trackplanner/profile_panel.py) · [Unit formatting](trackplanner/units.py)
- **Acceptance.** Match both independent siding distances within `1e-9 m` before display rounding. Verify that reversing the same route preserves both distances, the approach offers both turnout paths, and a diamond crossing offers only the connected through path from the selected entry. Open the dialog from **View** in read-only and editable layouts. Verify approximately `256.6692 mm` and `253.0099 mm`, or `10.10509 in` and `9.96102 in` with inches selected.

##### 2. Return a structured joint error from the serializer

- Add an `EditFailure` subtype carrying the recorded `Joint`, the positional gap in meters, and the absolute heading error in degrees. Preserve the existing comparison rules and first-failure order. Flag a gap greater than **0.0001 mm** or a heading error greater than **0.000001°**. Preserve the existing same-part rejection and generic error handling. Check alignment at the shared serialization boundary for library saves and current-layout exports. [Serializer](trackplanner/editing.py) · [Library save](trackplanner/library.py)
- **Acceptance.** Verify that the gap, heading, and combined fixtures return the exact connector pair and measured discrepancies. Test values below and above both limits, including a heading comparison across 0° and 360°. Verify that the open-end control round-trips. Instrument the serializer’s alignment check and confirm that import, measurement, an unrelated edit, undo, and redo invoke it zero times. The importer still performs its structural checks.

##### 3. Connect Save and Export to the same canvas action

- Use one handler to present the typed error from **Save to library**, **Export .trackapp**, and **Save native copy**. Show both part IDs and connector indices. Show the measured gap in millimeters, the heading error in degrees, or both when both limits fail. Preserve enough precision to explain a near-limit failure. **Recover original** continues to copy the imported bytes through its existing path. [Save and export entry points](trackplanner/desktop.py)
- On **Locate joint**, bring the canvas forward and frame both endpoints with room for their markers. Give the markers distinct shapes and labels so they remain identifiable when the endpoints map to the same pixel. Clear the action and markers when the layout snapshot changes or the operation is retried. Use the existing **Disconnect** and **Snap and join** controls for repair. [Canvas transforms and markers](trackplanner/canvas.py) · [Editor repair controls](trackplanner/editor_panel.py)
- **Save acceptance.** Import the gap fixture and make the unrelated edit. Pan away, attempt **Save to library**, and activate **Locate joint**. Verify that the camera brings both connectors into view, the library revision stays intact, and the unsaved edit remains available. Reconnect `2[1]` to `1[0]`, retry Save, and reopen the repaired library plan.
- **Export acceptance.** Import the heading fixture and use the regular export action and file picker. Verify that the failed export leaves the destination untouched. Locate the joint and distinguish both markers at the coincident point. Repair it, retry Export, and reopen the output to verify the recorded joint. Verify keyboard activation and clearing the old error when switching layouts.

##### 4. Integrate and verify

Run the focused measurement, editing, and Qt desktop tests as each task is completed. Measurement and the structured serializer error can proceed independently. The shared Save and Export UI follows the structured error. Once both features are integrated, run one command per terminal concurrently against the same stable checkout. [Verification cadence](#verification-cadence)

```bash
QT_QPA_PLATFORM=offscreen TRACKPLANNER_CATALOG=sqlite .venv/bin/python -m unittest discover -s tests -v
TRACKPLANNER_CATALOG=file QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests -v
```

On GNOME Wayland, measure the siding, repair and retry Save, and repair and retry Export. Verify keyboard access and both coincident markers at fractional display scaling. When a release candidate includes the milestone, use the frozen candidate for the installed upgrade, both-backend reopen, and socket-trace checks. [Installed acceptance procedure](docs/phase-4-review.md#installed-acceptance)

### Milestone 2. Lay and reuse sectional track faster

The development checkout implements placement, group copy and paste, personal stock, and the TOMIX slab-straight family. [Desktop guide](README.md#browse-track-and-choose-units) · [Workshop checks](tests/test_sectional_workshop.py) · [Combined desktop restart walkthrough](tools/gnome/exercise_reuse.py)

**Medium** for existing geometry types. Qualify placement, copy and paste, owned stock, and one catalog expansion independently. [Editing goals](docs/future-goals.md#editing-and-projects) · [Track geometry](docs/future-goals.md#track-systems-and-geometry) · [Parts inventory](docs/future-goals.md#parts-inventory)

- **Placement.** Coordinate drag-to-join with the catalog grid and Preferences filtering. Reuse connector compatibility and undo. Check target selection near two plausible ends, cancellation, and undo of one drop before qualifying repeated placement. [Catalog placement](#type-grid-browsing-and-repeated-placement) · [Preferences sequence](#preferences-and-interface-appearance)
- **Copy and paste.** Remap instance IDs and preserve joints internal to the selection. Paste a turnout with connected track and verify the copied joints and undo.
- **Owned stock.** Let the user record, update and view owned track and quantities in a personal inventory saved locally and shared across plans. Key counts by qualified part ID. Restart QTrack, open the inventory and verify the saved quantities. Verify the shopping-list shortage for a part used by two plans against that inventory. Prepare the mixed-pack fixture for Phase 6 in parallel. [Retail packs](#reference-collections-and-their-prerequisites)
- **Catalog expansion.** Use manufacturer dimensions to qualify one family in a track system. Check the article IDs, connector positions and headings, and reopen a representative joined layout with both catalog backends.

### Milestone 3. Design a buildable board and route

**High.** Shape the board around track, draw flex, close gaps and design ramps and helixes. Prove the geometry and persistence in small layouts before adding the tools that use them. [Track geometry](docs/future-goals.md#track-systems-and-geometry) · [Boards and elevations](docs/future-goals.md#boards-and-elevations)

- **Stacked routes.** Start the feasibility check early. The current profile model rejects a route that returns to the same fixed endpoint at a different height. Save and reopen a small stacked route with known heights and measured clearance before extending the elevation workshop for helixes. [Current profile constraint](docs/elevation-workshop.md#set-the-railhead-profile)
- **Board openings.** Save and reopen a plan with a board opening. Use the verified board representation for tools that shape the board around track.
- **Flex and gap closure.** Save and reopen one flex segment with known length and end tangents. A sectional gap preview can use existing geometry. Flex-assisted closure follows the flex check.
- **Integration.** Combine a board opening, flex curve and stacked route in one plan after the individual checks pass. Verify end tangents, rise per turn and overhead clearance after reopening. Confirm that an impossible connection leaves the original layout usable.

The development checkout implements these construction tools. [Workshop and combined native example](docs/construction-workshop.md) · [Geometry fixtures](tests/test_buildable.py) · [Qt and cross-catalog restart checks](tests/test_construction_desktop.py)

### Milestone 4. Check a layout against the trains that will use it

**High.** Check rolling stock against sidings, curves and structures, preview repairs, and try a shunting move in 2D. [Plan checks](docs/future-goals.md#plan-checks) · [Operations](docs/future-goals.md#operations-and-visualization)

1. Introduce train profiles and turnout state on existing sectional track. Verify that a long train flags a siding that fits a short train and that a train follows the selected turnout branch.
2. Use a verified finding to preview, apply and undo a repair. Add shunting controls after the route traversal check passes.
3. Add checks that need flex geometry or stacked clearance as the corresponding milestone 3 checks pass.

### Milestone 5. Import layouts from other programs

**Medium** for sectional XTrackCAD layouts and **high** for broader coverage. Qualify one additional format at a time. [Import goals](docs/future-goals.md#opening-plans-from-other-programs)

1. Acquire an XTrackCAD sample early with a turnout, adjoining sectional track and a known unsupported record. Record the expected article mapping, coordinates and headings independently of the reader.
2. Qualify the sectional import using the current model. Compare the turnout and adjoining endpoints with the source, account for unsupported records in the preview, and verify that the original bytes remain recoverable.
3. Add flex, elevation and layers as their representations become available. Verify each with its own fixture. Qualify later formats separately.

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

### Preferences sequence and checks

1. **Existing settings.** Start with the Preferences page and the existing settings and update paths for units, grid visibility, and catalog view. Verify that a profile saved by the previous version retains its choices, that changes in either control stay synchronized, and that the choices survive restart. Milestone 1 measurement can use the existing units path. [Current settings](trackplanner/desktop.py)
2. **Catalog settings.** Add startup scale and brand and system exclusions before the final milestone 2 placement integration. Apply consistent eligibility to the list, grid and quick placement, and retain connector compatibility. Coordinate brand metadata with catalog additions so SQLite and JSON use the same inputs. Verify a fresh profile with **Any scale** and all systems included, then choose a startup scale and omit a whole brand and an individual system from another brand. Check that all three choices survive restart, that a browsing scale change applies only to the session, and that a saved layout containing an omitted part still opens. [Milestone 2 placement](#milestone-2-lay-and-reuse-sectional-track-faster)
3. **Appearance and installed acceptance.** Probe the theme controls on GNOME Wayland early while settings work proceeds. Change the system appearance with QTrack open and verify that both manual overrides apply immediately. During the installed candidate upgrade, verify that existing settings and plans carry forward, the selected theme survives restart, and returning to **System** resumes following the desktop. Check legibility in Preferences, menus, dialogs, the catalog, the layout canvas, and the elevation workshop. [Verification cadence](#verification-cadence)

## Phase 6. Offline reference collections

Begin catalog research and fixture preparation while milestones 1–5 are in progress. The first integrated reference collection adds local retail pack data and phase costs to the saved personal track inventory from milestone 2. Each later collection can be qualified as its own prerequisites become available. [Source locations, available fields and examples](docs/source-catalog-review.md#data-for-future-phases)

### Catalog qualification using existing geometry

Qualify manufacturer evidence in batches. Enter each article, production version where relevant, rail-end positions, headings, and routes in the ledger. Record unresolved measurements there as well. For a qualified batch, check the geometry and reopen representative joined layouts with both SQLite and JSON. [Catalog authoring and checks](docs/qt-and-catalog-review.md#edit-a-catalog-record) · [Article ledger](docs/evidence/catalog-article-ledger.csv)

| Work | Next evidence to obtain |
| --- | --- |
| Fixed sections and legacy articles | Start with the 59 crossings, 58 curves and 50 article or length questions. Resolve both through lengths and the intersection position on Hornby R614/R615 and LGB 13100. Obtain center-rail drawings for the Atlas three-rail curves. |
| Turnouts and compound routes | **128 of 312 turnout records remain open.** Measure bare leads and exits for 36, calibrate templates for 65, trace compound routes for 25, and identify the tooling on two Lionel 1122 records. The latest six lead holds are Life-Like Power-Loc N 7810/7811 and HO 21305/21306, and American Flyer R20 command 6-47940/6-47941. Assess the 79 earlier parallel or compound records separately against the current route model and retain their ledger dispositions. [Turnout work by blocker and article](docs/turnout-drawing-review.md#remaining-work) · [Open questions on placeable parts](docs/turnout-drawing-review.md#evidence-gaps-on-placeable-parts) · [24-article measurements](docs/turnout-article-leads.md) |

### Reference collections and their prerequisites

| Collection | Prerequisite and completion check |
| --- | --- |
| Retail packs, owned stock and phase costs | Depends on the milestone 2 personal inventory, where the user can save owned track quantities locally and view them after restart. Prepare the mixed TOMIX 1099 fixture while that work proceeds. Record supplier, date, currency and pack contents. Starting from the saved inventory, reconcile two build phases using whole packs, both lengths from TOMIX 1099, and spares carried forward. [Owned stock](#milestone-2-lay-and-reuse-sectional-track-faster) |
| Starting layouts and T-TRAK modules | Prepare one Kato module early. Once local records can hold the footprint, access requirements, bill of materials and mating tracks, generate and reopen the module. Verify both 310 mm runs, the edge offset, and the mating ends against its dimensions. |
| Room, scenery and benchwork components | Collect dimensions early. Integrate with the relevant milestone 3 board and clearance work. Record door swings, access envelopes, scaled footprints and stock sizes. Reopen a room, flag an obstructed aisle and reproduce its cut list. |
| Equipment profiles and planning rules | Collect sources early and integrate with milestone 4 train profiles. Record rolling-stock dimensions, units and sources. Distinguish measured operating limits from estimates. Compare two trains on the same route and identify which limit produced a warning. |

### Wiring and track needing new models

Collect requirements and fixtures early. Schedule implementation for each group once its required representation is defined. [Qualification criteria](docs/manufacturer-track-review.md#remaining-work) · [Article ledger](docs/evidence/catalog-article-ledger.csv)

- **Wiring components.** Define electrical terminals and insulated rail boundaries. Model gaps, feeders, blocks or districts, and reversing sections. Reopen a small wired layout and verify its circuit boundaries independently of geometric joins.
- **Track needing a different end or operating model.** Review 44 Märklin center-stud records, 33 terminating routes, 14 cant/transition records, 13 interface or circuit cases, 10 variable geometries, six pack or host-track cases and four turntable interfaces. Specify the required end states, pack contents or moving geometry for each group before implementation.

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
