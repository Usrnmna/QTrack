# QTrack roadmap

The development checkout includes the lay, check and export workflow and optional offline reference collections. The remaining catalog work depends on additional manufacturer evidence or a separately approved geometry model. [Completed workflows and verification](docs/completed-workflows.md)

## Phase 6. Lay, check and export a plan

Keep the first-launch placement check as a regression gate. With fresh settings and an empty library, drag a catalog row onto the blank board, join a second piece and undo the drop. Expect two pieces and one joint before Undo, then one piece and zero joints. Repeat with the grid hidden. Snap sensitivity, grid sizing, filters, geometry checks, PNG export and all reference collections remain optional. [Desktop placement controls](README.md#browse-track-and-choose-units) · [Placement acceptance fixtures](tests/test_magnetic_workshop.py) · [Geometry and image fixtures](docs/plan-inspection.md)

## Phase 6. Offline reference collections

Retain the editable blank-board entry point alongside the optional starting layout. Reopen the native reference example across catalog backends and verify its section IDs, room measurements, cut list and insulated rail terminals. Kato T-TRAK modules remain deferred. [Reference collections and fixtures](docs/offline-references.md)

### Catalog qualification using existing geometry

The ledger holds 472 source records. Record article-specific dimensions, rail-end positions, headings and routes before admitting further batches. Preserve existing IDs and geometry and cross-reopen the joined examples with the two generated catalogs. [Phase 6 qualification and outstanding evidence](docs/phase-6-catalog.md) · [Article ledger](docs/evidence/catalog-article-ledger.csv) · [Authoring and checks](docs/qt-and-catalog-review.md#edit-a-catalog-record)

- **Fixed sections.** Resolve the remaining 53 crossing, 42 curve and 50 article-identity or length questions from numbered manufacturer sources.
- **Turnouts.** Resolve bare leads and exits for 36 records, calibrate 63 templates, trace 23 compound turnout geometries and identify two Lionel 1122 production variants. The separate parallel or compound group retains 79 holds. [Drawing review](docs/turnout-drawing-review.md#remaining-work)
- **Different geometry models.** Center studs, terminating routes, cant and transitions, circuit interfaces, adjustable geometry and moving turntable exits require their own modeling decisions. Structures supplied without track need evidence of the installed rail path. [Geometry blockers](docs/manufacturer-track-review.md#remaining-work)

## Preferences and interface appearance

The remaining appearance work is a **System / Light / Dark** setting. Verify that System follows GNOME while the window is open, overrides apply immediately and persist after restart, and returning to System resumes following the desktop. Check legibility in menus, dialogs, thumbnails, the canvas and the elevation workshop at fractional scaling. Verify existing plans and preferences survive an installed upgrade when a candidate includes this work. [Preferences implementation plan](docs/superpowers/plans/2026-11-27-preferences-and-interface-appearance.md)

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
