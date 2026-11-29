# Completed QTrack workflows

The local **0.9.0-rc.2** candidate includes the workflows below. The linked fixtures and guides record their development checks. Artifact-specific results belong in the [RC2 release notes](releases/0.9.0-rc.2.md). The [published RC1 baseline](releases/0.9.0-rc.1.md) retains its own upgrade and socket-trace evidence. [Remaining qualification](../ROADMAP.md)

## Sectional-19 catalog and joined layouts

The catalog contains 982 definitions in 44 systems. Of 452 previously held source records, 26 qualified for new sections and six resolved to sets or accessories. One green Kato span from a set received its own definition. Fourteen joined examples passed SQLite library Save, JSON reopen and native Save As, then SQLite reopen on GNOME Wayland. The six reviewed PECO Code 100 Insulfrog turnouts remain among the 420 holds pending independent mating-plane and exit measurements. [Per-article decisions, dimensions and reopen results](catalog-qualification-sectional-19.md) · [Native examples](../tests/fixtures/sectional-19/)

## Atlas No. 5 branch and sectional-18 catalog

Atlas N 2050, 2030 and 2002 form a turnout, reverse curve and straight. The branch measures 458.830110 mm along track and 457.531573 mm between ends. Undo and Redo remove and restore the final straight and joint. Both backends reopened the saved layout. [Fixture](../tests/fixtures/atlas-no5-reverse-curve.trackplan) · [Nineteen joined examples and measurement basis](catalog-qualification.md)

## Hornby TT:120 closed oval

Two TT8002 straights and twelve TT8003 curves form a 700 × 534 mm centerline oval. The last magnetic drop makes both closing joints. Undo and Redo return the layout to 13 pieces and 12 joints, then 14 pieces and 14 joints. One circuit measures 2009.610477 mm. The UI-built library plan reopened under JSON and its native copy under SQLite. [Fixture](../tests/fixtures/hornby-tt-oval.trackplan) · [Construction and independent expectations](indexed-track-interfaces.md#hornby-tt-first-radius-oval)

## Catalog interfaces, plan checks and tiled templates

Kato 20-045 provides a 62 mm transition from UNITRACK to Minitrix. BRIO 33341 uses a pin and socket. Placement checks the indexed interface on each end. A missing transition can be located, ignored for the session and repaired. Reverse curves, flex radius and fixed accessory clearances have separate criteria. [Indexed interfaces](indexed-track-interfaces.md) · [Findings](plan-inspection.md) · [Precision checks](precision-checks.md)

The two-sheet A4 example preserves the rails and opening across the seam. Digital measurements gave 100.0001 mm for the bar and 100.0 mm across the assembled opening. The physical print-and-measure check remains pending. [PDF and assembly instructions](tiled-template.md)

## Milestone 1. Measure track and locate a failed joint

The curved siding measured 256.669237 mm along track and 253.009909 mm straight-line in both directions. A 2 mm gap and coincident ends with a 1° heading error each blocked Save and export until repaired. Locate marks both ends, preserves edits and supports keyboard access. Open ends remain valid. Default joint thresholds are 0.0001 mm and 0.000001°. [Measurement and repair tests](../tests/test_track_inspection.py) · [Installed RC1 evidence](releases/0.9.0-rc.1.md)

## Milestone 2. Lay and reuse sectional track

Catalog-list and Type-grid placement share filters, compatible connectors and one-step Undo. The PIKO R3 walkthrough exercised repeated drops, cancellation and navigation focus. Pasting a group allocates fresh IDs and keeps internal joints and complete profiles. A shared inventory of three straights yielded zero missing on a plan requiring two and two missing on a plan requiring five after restart. [Placement checks](../tests/test_sectional_workshop.py) · [Copy and stock fixtures](../tests/test_milestone_two.py)

## Milestone 3. Design a buildable board and route

The editable board supports polygonal openings, flex track, gap closure and a helix. The two-turn example rises 100 mm per revolution at a 500 mm radius. Its 3.183099% grade leaves 85 mm from lower railhead to deck underside. Both backends reopened the nine flex sections and eight joints. [Construction guide and checks](construction-workshop.md) · [Native example](examples/helix-board.trackplan)

## Milestone 4. Check a layout against its trains

The 200 mm local fits the 254 mm siding with 54 mm spare. The 300 mm freight is 46 mm short. Applying a 127 mm extension leaves 81 mm spare, and Undo restores the original siding. The shunting exercise leaves the locomotive on section 4 and the uncoupled car on section 9. The overpass scenario has 90 mm below the deck and a 95 mm freight. [Examples, controls and verification](train-workshop.md)

## Phase 6. Lay, check and export a plan

First-launch placement works on the blank board. Magnetic previews support loop closure, moving a connected group and holding Shift to bypass snapping. Grid size and sensitivity are optional. Geometry findings locate a problem on the board. PNG export fits the whole plan, including outlying track. Offline reference collections provide room dimensions, framing cuts and electrical examples. [Placement tests](../tests/test_magnetic_workshop.py) · [Checks and PNG export](plan-inspection.md) · [Reference fixtures](offline-references.md)

## Editing and projects

A paired turnout can change hand during placement. Strand selection, locking, deletion, labels, pinned measurements and calibrated tracings survive the relevant native save workflows. Selection and edit Undo/Redo lasts for the open session. The library supports duplicate, trash and restore, and optional practice exercises run in English and French. Same-host tracing relocation passed with the original image removed. Transfer to a second physical computer remains pending. [Handed placement](handed-placement.md) · [Annotations and tracing](editor-annotations.md) · [Projects and practice](projects-and-practice.md)

### Inch measurements on a 1/64 in ruler

The 62 mm Kato straight displays as ≈2 7/16 in. Checking 1,954 distinct catalog readings put every rounded value within half a ruler division. Editing other coordinates preserved the exact stored length. [Ruler regression tests](../tests/test_units.py)

## Preferences and interface appearance

System follows GNOME appearance while the plan stays open. Light and Dark persist across restart. The development walkthrough on Wayland at 133⅓% checked both overrides and the return to live System following. Catalog thumbnails, canvas, markers and elevation chart updated while preserving plan and edit history. [Walkthrough](../tools/gnome/exercise_appearance.py) · [Screenshots](../README.md#choose-the-interface-appearance)

## Recorded verification

Release records identify the precise bundle, coverage and pending checks. RC1 passed 66 tests per backend and its installed lifecycle checks. The RC2 notes give the current concurrent SQLite and JSON results, archive verification and candidate desktop observations. [RC1](releases/0.9.0-rc.1.md) · [RC2](releases/0.9.0-rc.2.md)
