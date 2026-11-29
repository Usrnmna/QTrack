# QTrack roadmap

## Remaining qualification for catalog, checks and tiled templates

The first catalog batch, on-demand findings, precision checks and A4 tiled export are available in the development checkout. Development results and fixtures are recorded in [completed workflows](docs/completed-workflows.md#catalog-interfaces-plan-checks-and-tiled-templates).

- **Physical template check.** Print both pages of the [transition-board template](docs/examples/transition-template-a4.pdf) on A4 at 100%. Measure each calibration bar, align both pairs of crosshairs, and measure the 100 mm opening across the assembled join. Record the physical readings alongside the [PDF measurements](docs/tiled-template.md#digital-measurements).
- **Installed qualification.** The local [0.9.0-rc.2 candidate](docs/releases/0.9.0-rc.2.md) includes these changes. The RC1 upgrade, both-catalog reopen of its saved junction and lifecycle traces passed. In a feature-specific installed run, reopen the shared transition plan and the [Hornby TT oval](tests/fixtures/hornby-tt-oval.trackplan) with both catalogs and run the installed checks. For the oval, verify 14 indexed joints and a 2009.61 mm circuit. [Installed acceptance](docs/phase-4-review.md#installed-acceptance)

## Preferences and interface appearance

System, Light and Dark are complete in the development checkout. The local RC2 bundle includes appearance. The installed upgrade preserved the saved measurement unit. Check initial System behavior for a profile without a theme key, override persistence across restart, and live desktop changes in the installed application. The frozen Milestone 1 candidate predates this feature. [Development results](docs/completed-workflows.md#preferences-and-interface-appearance) · [Installed acceptance](docs/phase-4-review.md#installed-acceptance) · [Appearance plan](docs/superpowers/plans/2026-11-27-preferences-and-interface-appearance.md)

## Editing and projects — remaining qualification

One physical check remains. Copy a saved native project with a calibrated tracing to a second machine that lacks the original image. Reopen it and compare its alignment and measured distance with the source. Same-host relocation already passed with the source image removed, an empty library and a new process. [Tracing fixture and expected measurements](docs/editor-annotations.md) · [Completed editing workflows](docs/completed-workflows.md#editing-and-projects)

## Catalog qualification using existing geometry

The ledger retains 420 source records requiring further evidence or a modeling decision. For each admission, preserve existing IDs and ordered connectors, regenerate both catalogs and cross-reopen a joined example. [Sectional-19 measurements and reconciliation](docs/catalog-qualification-sectional-19.md) · [Article ledger](docs/evidence/catalog-article-ledger.csv) · [Authoring checks](docs/qt-and-catalog-review.md#edit-a-catalog-record)

- **Fixed sections.** Resolve 48 crossing geometries, 34 curve geometries and 24 article identities or rail lengths. For Fleischmann 22245, check the 112.6 mm route against the 33.6 mm spacing on the numbered assembly drawing.
- **Turnouts and parallel sections.** Establish 36 bare leads and exits, measure 57 numbered templates, trace 23 compound turnout geometries and distinguish the two Lionel 1122 production variants. Another 77 rows require independent parallel paths or explicit compound routes. For the PECO large N pair, measure the branch mating planes and exit tangents. For Code 100 SL-91/92 and SL-95/96, obtain independent bare branch-face positions for each hand. For SL-88/89, establish the terminal heading as well as the face position. Each size's plan sheet repeats one photograph across both hands. [Code 100 rail-face measurements and missing dimensions](docs/catalog-qualification-sectional-19.md#code-100-insulfrog-rail-end-review) · [Turnout drawing review](docs/turnout-drawing-review.md)
- **Interfaces and moving geometry.** Resolve 44 stud-contact, 33 terminating, 14 canted, 10 variable, 11 interface/circuit, one pack/host and six turntable records. Obtain separate approval for any change to the geometry or interface model. [Family-specific blockers](docs/manufacturer-track-review.md#remaining-work)

## Milestone 4 — installed qualification

The development checkout includes train checks, siding-extension previews and 2D shunting. The local RC2 bundle includes these controls. The shared upgrade and socket checks passed with the RC1 junction. Complete the feature-specific installed train walkthrough. [Development checks](docs/completed-workflows.md#milestone-4-check-a-layout-against-its-trains) · [Switching fixture](docs/train-workshop.md)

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

Keep the first-launch placement check as a regression gate. With fresh settings and an empty library, drag a catalog row onto the blank board, join a second piece and undo the drop. Expect two pieces and one joint before Undo, then one piece and zero joints. Repeat with the grid hidden. Snap sensitivity, grid sizing, filters, geometry checks, template and image export, and all reference collections remain optional. [Desktop placement controls](README.md#browse-track-and-choose-units) · [Placement acceptance fixtures](tests/test_magnetic_workshop.py) · [Geometry and image fixtures](docs/plan-inspection.md)

### Phase 6. Offline reference collections

Retain the editable blank-board entry point alongside the optional starting layout. Reopen the native reference example across catalog backends and verify its section IDs, room measurements, cut list and insulated rail terminals. Kato T-TRAK modules remain deferred. [Reference collections and fixtures](docs/offline-references.md)

### Release candidate version check

Before preparing an authorized candidate, compare the included changes with the last distributed release. Apply the patch, minor and major criteria and record the baseline, chosen version and rationale. Increment the candidate suffix for a changed candidate targeting the same release if its predecessor was distributed. Freeze the candidate, upgrade a disposable installation, reopen the same plan with both backends and repeat the installed GUI and socket-trace checks. [Versioning policy](VERSIONING.md) · [Installed acceptance procedure](docs/phase-4-review.md#installed-acceptance)
