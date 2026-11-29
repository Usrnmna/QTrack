# QTrack roadmap

Phase 6 adds a workflow for laying connected track from the catalog list, checking its geometry and exporting the plan as an image. Offline reference collections and catalog qualification can proceed independently. Kato T-TRAK modules remain deferred. [Completed workflows and verification](docs/completed-workflows.md)

## Phase 6. Lay, check and export a plan

### First launch and first drop

**A new user must be able to lay track immediately with the defaults.** On first launch, make an editable blank canvas and draggable catalog parts available together. The user can drop the first piece anywhere, then bring a second piece near a compatible free end to snap it into place. Choose a valid connector automatically for a straightforward join. Show the proposed connection under the pointer and allow free placement away from a target. A deliberate connector or turnout-exit choice remains available when needed.

Grid visibility and spacing, display units, catalog filters, connector overrides, joint-warning limits, geometry checks, PNG export and reference collections are optional. None may be a setup step for ordinary placement. Keep advanced controls in context or in Preferences. Use the existing safe compatibility and join checks automatically.

**Fresh-profile acceptance.** Launch QTrack with empty application settings and a fresh library. From the initial window, drag one visible catalog article onto the blank canvas and drop a second compatible section at its end. Expect two parts and one indexed joint. Undo once and expect one part and zero joints. Complete this without opening Preferences, choosing a scale or system, selecting a connector index, running a check, importing a plan or dismissing a setup wizard. Repeat with the grid hidden to confirm that snapping works independently of grid settings.

### Optional controls and detailed acceptance checks

1. **Set the canvas grid square size.** Extend **Edit → Preferences… → Layout** with a choice of automatic spacing (the existing zoom-dependent behavior) or a fixed square size. Remember separate positive values for metric and imperial units. For example, set 10 mm for metric and ¼ in for imperial. Switch units, pan, zoom, hide and show the grid, then restart. A 127 mm straight should span 12.7 metric squares or 20 imperial squares at those settings. Keep the grid anchored at the world origin. Changing spacing affects the display only and is independent of connector snapping. [Current grid drawing](trackplanner/canvas.py) · [Layout preferences](trackplanner/preferences.py)

2. **Drag a Catalog list row onto the canvas.** Keep the filtered list beside the editable canvas and reuse the Type grid placement behavior. Drag an article row using the selected connector, show the track outline and eligible open ends, and preview the pose that the drop will commit. Compare list and Type grid drops for the same article and destination. Check free placement, a snapped indexed joint, and two equally close valid targets (distance, then part ID and connector index). Each successful drop takes one Undo. Escape or release outside the canvas cancels. Preserve the list filters, selected row and scroll position for repeated drops. Verify read-only layouts stay read-only. [Existing Type grid placement](trackplanner/desktop.py) · [Placement walkthrough](tests/test_sectional_workshop.py)

3. **Snap track end to end and close a loop.** Starting at a chosen open connector, place each successive piece in the direction of the preceding piece’s exit. Highlight the moving and target connectors and preview the aligned position and opposing headings. Support the same magnetic interaction when dragging a placed piece by an open end. Move its connected group rigidly and preserve internal joints. Use the existing rules for compatible systems, occupied connectors and aligned loop closure. At a turnout, use the chosen exit. When a final piece also meets the starting piece’s opposite open connector within the editor’s join tolerances, preview and record both joints in the same drop. An almost-closed loop keeps its gap visible and its unmatched ends open. [Join and rigid-group rules](trackplanner/editing.py)

   **Loop acceptance.** Place one PIKO R3 35213 curve, then add eleven more in the same direction. Twelve 30° curves should give twelve distinct pieces, twelve indexed joints and zero open ends. Undo the last drop to recover eleven pieces, ten joints and two open ends. Redo, save and reopen, then trace the connections around the loop back to the opposite connector of the first piece. Repeat the last drop with a 7.5° R3 35214 and verify that it attaches at the chosen end and leaves the loop open. Also try an occupied end, an incompatible system and Escape during a drag. [PIKO curve dimensions](catalog/parts/g-piko.toml)

4. **Run basic geometry checks on demand.** Report trackbed extending past the board edge or into an opening, duplicate sections at the same pose, compatible coincident ends left unjoined, and abutting incompatible ends that need a transition. Identify the affected pieces, connector indices where relevant, and their location on the canvas. Prepare a small plan for each finding and controls with a valid joined loop, an intentional open siding and a diamond crossing. Check that a corrected finding clears on rerun and that inspection preserves the layout, undo history and existing Save/Export joint validation. Precision and train-specific checks retain their separate scope. [Plan checks](docs/future-goals.md#plan-checks)

5. **Export the whole plan as PNG.** Offer a local PNG export for read-only and editable plans at a chosen pixel size. Fit the board, openings and all placed track with margins, preserve aspect ratio and use a consistent background. Pan and zoom away before exporting a fixture with track beyond the board. Reopen the PNG in an image viewer and verify its pixel dimensions, the visible board opening and the complete outlying track. Check that exporting or canceling preserves the plan, camera and undo history.

**Combined desktop check.** On GNOME Wayland, complete the fresh-profile placement check first. Then try the optional controls: select a grid spacing, drag curves from the Catalog list to build and close the loop, undo and redo the final drop, run the geometry checks and export the plan. Reopen the saved layout with the other catalog backend and inspect the PNG separately. Apply the [verification cadence](#verification-cadence) to the integrated checkout.

## Phase 6. Offline reference collections

| Deliverable | Next implementation and acceptance check |
| --- | --- |
| Starting layouts | Record the source, footprint, access requirements, individual sections and joints of a starting plan. Generate, save and reopen the plan, then verify its dimensions and connections. |
| Rooms, scenery and benchwork | Build on the existing board and clearance tools. Record door swings, access envelopes, scaled footprints and framing stock dimensions. Reopen a room with an obstruction, identify the aisle that is too narrow and reproduce the framing cut list. |
| Equipment dimensions and planning rules | Collect model and prototype dimensions with units and sources. Distinguish measured operating limits from estimates. Train-specific route warnings depend on the deferred Milestone 4 train profiles. |
| Wiring | Define terminals and insulated rail boundaries before adding feeders, blocks, districts and reversing sections. Reopen a loop with a gap and two feeders and verify circuit boundaries independently of geometric joints. |

[Source fields and verification examples](docs/source-catalog-review.md#data-for-future-phases) · [Existing board and clearance tools](docs/construction-workshop.md)

### Catalog qualification using existing geometry

The article ledger has 498 held records, including 128 turnouts. Qualify each batch against manufacturer dimensions. Preserve existing article IDs and connector ordering. Record unresolved dimensions in the ledger. Regenerate SQLite and JSON and verify independently calculated endpoints, outward headings and routes. Save a representative joined layout with each backend and reopen it with the other. [Article ledger](docs/evidence/catalog-article-ledger.csv) · [Catalog authoring and checks](docs/qt-and-catalog-review.md#edit-a-catalog-record)

- **Fixed sections.** Resolve crossing lengths and intersection positions for Hornby R614/R615 and LGB 13100. Obtain center-rail drawings for Atlas three-rail curves. The ledger identifies 59 crossing, 58 curve and 50 article-identity or length questions.
- **Turnouts.** Measure bare leads and exits for 36 records, calibrate templates for 65, trace compound routes for 25 and identify the tooling on two Lionel 1122 records. The 79 parallel or compound records have separate dispositions. [Outstanding measurements by article](docs/turnout-drawing-review.md#remaining-work)
- **Track requiring a different model.** Define the connector, route or moving geometry before qualifying center-stud track, terminating routes, cant and transitions, circuit interfaces, variable geometry and turntable interfaces. Identify the installed rail path where a structure depends on a separate track section. [Geometry blockers and examples](docs/manufacturer-track-review.md#remaining-work)

## Preferences and interface appearance

The existing Layout and Catalog preferences provide the starting point for the Phase 6 grid-spacing control. The remaining appearance work is a **System / Light / Dark** setting. Verify that System follows GNOME while the window is open, overrides apply immediately and persist after restart, and returning to System resumes following the desktop. Check legibility in menus, dialogs, thumbnails, the canvas and the elevation workshop at fractional scaling. Verify existing plans and preferences survive an installed upgrade when a candidate includes this work. [Preferences implementation plan](docs/superpowers/plans/2026-11-27-preferences-and-interface-appearance.md)

## Optional future milestones

- **Milestone 4 — Check a layout against its trains.** Train profiles, turnout state, train-specific fit and clearance findings, repair previews and 2D shunting remain deferred. [Scope and acceptance checks](docs/future-goals.md#optional-milestones)
- **Milestone 5 — Import layouts from other programs.** Additional readers remain deferred, starting with sectional XTrackCAD import. [Reader fixtures and acceptance checks](docs/future-goals.md#opening-plans-from-other-programs)

Other unscheduled goals include tiled PDF and DXF exports, richer editing, layers, 3D and additional native platforms. [Feature backlog](docs/future-goals.md) · [Native desktop targets](docs/future-goals.md#native-desktop-releases)

## Verification cadence

Run focused tests as each feature lands and catalog authoring checks when catalog inputs change. Run the two full suites concurrently in separate processes against the same stable checkout. Exercise changed desktop controls on GNOME Wayland. [Catalog and test commands](docs/qt-and-catalog-review.md#edit-a-catalog-record) · [CI workflow](.github/workflows/ci.yml)

```bash
QT_QPA_PLATFORM=offscreen TRACKPLANNER_CATALOG=sqlite .venv/bin/python -m unittest discover -s tests -v
QT_QPA_PLATFORM=offscreen TRACKPLANNER_CATALOG=file .venv/bin/python -m unittest discover -s tests -v
```

### Release candidate version check

Before preparing an authorized candidate, compare the included changes with the last distributed release. Apply the patch, minor and major criteria and record the baseline, chosen version and rationale. Increment the candidate suffix for a changed candidate targeting the same release if its predecessor was distributed. Freeze the candidate, upgrade a disposable installation, reopen the same plan with both backends and repeat the installed GUI and socket-trace checks. [Versioning policy](VERSIONING.md) · [Installed acceptance procedure](docs/phase-4-review.md#installed-acceptance)
