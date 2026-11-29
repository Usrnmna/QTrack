# QTrack roadmap

The development checkout includes the lay, check and export workflow and optional offline reference collections. The remaining catalog work depends on additional manufacturer evidence or a separately approved geometry model. [Completed workflows and verification](docs/completed-workflows.md)

## Editing and projects — remaining qualification

The development checkout includes the editor and library controls below. Qualification on a second physical machine is still open for the tracing workflow. Transfer a saved native project to a machine without the source image and compare its rendered alignment and calibrated distance. The same-host relocation check uses an empty library and removes the source image. Keep the following checks as regressions. Practice layouts, tracing assets, annotations and locks are optional. [Workflow fixtures and verified results](docs/completed-workflows.md#editing-and-projects) · [Editing and projects goals](docs/future-goals.md#editing-and-projects)

| Workflow | Acceptance check |
| --- | --- |
| Flip handed parts during placement | Flip a left-hand turnout preview to its actual right-hand catalog article. Verify the mapped connector, displayed outline and indexed joint on drop. Flipping twice restores the original choice. |
| Select and lock a strand | Select adjoining sections up to the next turnout. Show where selection stops and which sections are locked. Exercise move, copy and delete on the strand, including a move that would pull locked track through a joint. Unlock and repeat. |
| Place labels and pin measurements | Anchor a label and pin both a straight-line distance and an along-track measurement through a chosen turnout exit. Move the track, save and reopen. Verify the anchors, branch choice, values and displayed units. |
| Trace a local image or reference document | Import a local reference, align it to the board and calibrate its scale against a known distance. Move the native project to another machine and reopen it with the original asset path unavailable. Check alignment and scale. |
| Organize projects | Search, filter and sort the local library. Duplicate the saved working revision under a fresh project ID and edit the copy independently. Move a whole project to Trash and restore it with its original import and saved plan intact. |
| Undo and redo during the active editing session | Include deliberate canvas selection changes, such as selecting a strand, alongside completed edits. Select a strand, lock it and press **Ctrl+Z** twice. The first Undo releases the lock and the second restores the preceding selection. Redo replays both steps in order. Selection alone leaves the saved plan clean. A successful drop and its automatic selection take one Undo step together. Canceling a preview adds no step. |
| Guided practice and localized editor help | Provide optional offline exercises for an oval, a station and a board with a siding. Follow each exercise using the named desktop commands. Verify translated control labels, help text and measurement units together. |

Keep Undo history in memory for the active layout. Closing and reopening starts a fresh history from the explicitly saved plan. Autosave, crash-recovery drafts, persistent Undo history and revision restore points are outside this task. Library Trash applies to whole projects.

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

Other unscheduled goals include tiled PDF and DXF exports, layers, 3D and additional native platforms. [Feature backlog](docs/future-goals.md) · [Native desktop targets](docs/future-goals.md#native-desktop-releases)

## Verification cadence

Run focused tests as each feature lands and catalog authoring checks when catalog inputs change. Run the two full suites concurrently in separate processes against the same stable checkout. Exercise changed desktop controls on GNOME Wayland. [Catalog and test commands](docs/qt-and-catalog-review.md#edit-a-catalog-record) · [CI workflow](.github/workflows/ci.yml)

```bash
QT_QPA_PLATFORM=offscreen TRACKPLANNER_CATALOG=sqlite .venv/bin/python -m unittest discover -s tests -v
QT_QPA_PLATFORM=offscreen TRACKPLANNER_CATALOG=file .venv/bin/python -m unittest discover -s tests -v
```

### Release candidate version check

Before preparing an authorized candidate, compare the included changes with the last distributed release. Apply the patch, minor and major criteria and record the baseline, chosen version and rationale. Increment the candidate suffix for a changed candidate targeting the same release if its predecessor was distributed. Freeze the candidate, upgrade a disposable installation, reopen the same plan with both backends and repeat the installed GUI and socket-trace checks. [Versioning policy](VERSIONING.md) · [Installed acceptance procedure](docs/phase-4-review.md#installed-acceptance)
