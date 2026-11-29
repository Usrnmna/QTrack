# QTrack roadmap

Editing and projects is complete in the development checkout, including in-session Undo and Redo for selections and edits. Inch measurements now display the nearest 1/64 in while calculations, saved plans and joint checks retain full precision. [Completed workflows and verification](docs/completed-workflows.md#editing-and-projects)

## Next implementation sequence

1. **More manufacturers, scales, toy systems and transition pieces.** Qualify a first batch covering a manufacturer and scale new to the catalog, a toy track family and a real transition article. A family may cover more than one category. Use numbered manufacturer drawings or measured specimens to record dimensions, outward headings, connector order, mating type and routes. Verify matching and incompatible ends, including toy pin/socket direction and both interfaces of the transition. Regenerate SQLite and JSON through the catalog authoring tools. Place and join representative pieces in the editor, save with each backend and reopen with the other. Record evidence gaps against the affected articles. [Track systems and geometry](docs/future-goals.md#track-systems-and-geometry) · [Catalog qualification and ledger](#catalog-qualification-using-existing-geometry)
2. **Findings from broader plan checks and basic geometry checks.** Extend the on-demand Geometry checks panel and its Locate action. Identify affected parts or connectors, mark the location, and show the measurement and limit wherever the rule has one. Group repeated reports of the same cause while keeping distinct faults visible. An ignored finding stays hidden across unrelated edits, expires when its cause changes or clears, and can be reported again if the fault recurs. Verify the five existing cases for board edges, openings, duplicate placement, unjoined coincident ends and missing transitions. Use the new transition to exercise a real repair. Preserve the intentional open-end control and editing history. [Plan checks](docs/future-goals.md#plan-checks) · [Existing geometry fixtures](docs/plan-inspection.md)
3. **Precision geometry checks.** Use signed curvature along connected rail paths to identify reverse curves, and reuse the flex calculation to locate the tightest radius. State the criterion and source for each limit. Exercise opposite- and same-hand curves, reversal and radius values below, at and above the limit. Add placement checks for backdrops and fixed turntable footprints using their documented dimensions and clearance requirements. Exercise clear, obstructed and missing-dimension cases through the same findings panel. Moving-table operation stays on its existing sequence. [Precision checks](docs/future-goals.md#plan-checks) · [Flex reference dimensions](docs/construction-workshop.md#reference-measurements)
4. **Full-size tiled PDF template.** Add an optional 1:1 A4 export for the board outline, openings and laid track. Map model dimensions to physical PDF page coordinates independently of zoom, display scale and display units. Number the tiles and include registration and calibration marks. Use a board and opening spanning a seam. Independently measure a 100 mm reference in the PDF, then align adjacent sheets printed at actual size (100%) and measure across their join. Record digital and physical results separately. [Printing specification](docs/future-goals.md#deferred-printing-and-drawing-exports)

Prepare focused fixtures first and reuse them across tasks. Qualify each task as it lands. Finish with the [shared verification cadence](#verification-cadence), including one integrated GNOME Wayland walkthrough and the first-launch placement regression.

## Preferences and interface appearance

System, Light and Dark are complete in the development checkout. When a separately authorized candidate includes appearance, upgrade a disposable installation with an existing plan and saved preferences. Check initial System behavior for a profile without a theme key, override persistence across restart, live desktop changes, and the normal installed reopen and socket-trace checks. The frozen Milestone 1 candidate predates this feature. [Development results](docs/completed-workflows.md#preferences-and-interface-appearance) · [Installed acceptance](docs/phase-4-review.md#installed-acceptance) · [Appearance plan](docs/superpowers/plans/2026-11-27-preferences-and-interface-appearance.md)

## Editing and projects — remaining qualification

One physical check remains. Copy a saved native project with a calibrated tracing to a second machine that lacks the original image. Reopen it and compare its alignment and measured distance with the source. Same-host relocation already passed with the source image removed, an empty library and a new process. [Tracing fixture and expected measurements](docs/editor-annotations.md) · [Completed editing workflows](docs/completed-workflows.md#editing-and-projects)

## Catalog qualification using existing geometry

The ledger lists 472 source records that still need evidence or a modeling decision. Record article-specific dimensions, rail-end positions, headings and routes before admitting further batches. Preserve existing IDs and geometry and cross-reopen the joined examples with the two generated catalogs. [Phase 6 qualification and outstanding evidence](docs/phase-6-catalog.md) · [Article ledger](docs/evidence/catalog-article-ledger.csv) · [Authoring and checks](docs/qt-and-catalog-review.md#edit-a-catalog-record)

- **Fixed sections.** Resolve the remaining 53 crossing, 42 curve and 50 article-identity or length questions from numbered manufacturer sources.
- **Turnouts.** Resolve bare leads and exits for 36 records, calibrate 63 templates, trace 23 compound turnout geometries and identify two Lionel 1122 production variants. The separate parallel or compound group retains 79 holds. [Drawing review](docs/turnout-drawing-review.md#remaining-work)
- **Different geometry models.** Center studs, terminating routes, cant and transitions, circuit interfaces, adjustable geometry and moving turntable exits require their own modeling decisions. Structures supplied without track need evidence of the installed rail path. [Geometry blockers](docs/manufacturer-track-review.md#remaining-work)

## Milestone 4 — installed qualification

The development checkout includes train checks, siding-extension previews and 2D shunting. When a separately authorized candidate includes this work, qualify the installed upgrade, both-backend reopen and socket traces. [Development checks](docs/completed-workflows.md#milestone-4-check-a-layout-against-its-trains) · [Switching fixture](docs/train-workshop.md)

## Optional future milestones

- **Milestone 5 — Import layouts from other programs.** Additional readers remain deferred, starting with sectional XTrackCAD import. [Reader fixtures and acceptance checks](docs/future-goals.md#opening-plans-from-other-programs)

Other unscheduled goals include DXF construction drawings, schematic control-panel exports, layers, 3D and additional native platforms. [Feature backlog](docs/future-goals.md) · [Native desktop targets](docs/future-goals.md#native-desktop-releases)

## Verification cadence

Run focused tests as each feature lands and catalog authoring checks when catalog inputs change. Run the two full suites concurrently in separate processes against the same stable checkout. Exercise changed desktop controls on GNOME Wayland. [Catalog and test commands](docs/qt-and-catalog-review.md#edit-a-catalog-record) · [CI workflow](.github/workflows/ci.yml)

```bash
QT_QPA_PLATFORM=offscreen TRACKPLANNER_CATALOG=sqlite .venv/bin/python -m unittest discover -s tests -v
QT_QPA_PLATFORM=offscreen TRACKPLANNER_CATALOG=file .venv/bin/python -m unittest discover -s tests -v
```

### Phase 6. Lay, check and export a plan

Keep the first-launch placement check as a regression gate. With fresh settings and an empty library, drag a catalog row onto the blank board, join a second piece and undo the drop. Expect two pieces and one joint before Undo, then one piece and zero joints. Repeat with the grid hidden. Snap sensitivity, grid sizing, filters, geometry checks, PNG export and all reference collections remain optional. [Desktop placement controls](README.md#browse-track-and-choose-units) · [Placement acceptance fixtures](tests/test_magnetic_workshop.py) · [Geometry and image fixtures](docs/plan-inspection.md)

### Phase 6. Offline reference collections

Retain the editable blank-board entry point alongside the optional starting layout. Reopen the native reference example across catalog backends and verify its section IDs, room measurements, cut list and insulated rail terminals. Kato T-TRAK modules remain deferred. [Reference collections and fixtures](docs/offline-references.md)

### Release candidate version check

Before preparing an authorized candidate, compare the included changes with the last distributed release. Apply the patch, minor and major criteria and record the baseline, chosen version and rationale. Increment the candidate suffix for a changed candidate targeting the same release if its predecessor was distributed. Freeze the candidate, upgrade a disposable installation, reopen the same plan with both backends and repeat the installed GUI and socket-trace checks. [Versioning policy](VERSIONING.md) · [Installed acceptance procedure](docs/phase-4-review.md#installed-acceptance)
