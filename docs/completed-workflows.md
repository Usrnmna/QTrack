# Completed QTrack workflows

Milestone 1 is in the frozen local Ubuntu candidate **0.9.0-rc.1** from `babef48`. Milestones 2 and 3 and the adjustable joint limits are verified in the development checkout through `1cf8c0e`. The installed qualification applies to the frozen candidate. [Candidate verification](releases/0.9.0-rc.1.md) · [Current roadmap](../ROADMAP.md)

## Milestone 1. Measure track and locate a failed joint

**View → Measure track…** follows a connected route in a read-only or editable plan. Choose a turnout branch, reverse the route, or stop at an open end. A diamond permits only its through path. The dialog reports centerline length and straight-line distance between the same endpoints in the selected units. Measurement preserves the plan and undo history.

The Atlas N Code 80 fixture joins a C-248-30 curve to the diverging end of a T-4L turnout, adds an S-127 siding straight and uses a second S-127 as the turnout approach. The curve and siding straight measure **256.669237 mm along track** and **253.009909 mm between ends** in either direction. The test compares both calculations before rounding within 1e-9 m. [Fixture, independent calculation and route choices](../tests/test_track_inspection.py)

**Locate joint** is keyboard accessible from a failed library Save, v3 export or native export. It frames both connector IDs with a labeled ring and square, including at coincident positions. The serializer reports the first failing joint and each exceeded limit. Ordinary edits skip the alignment scan. An intentional open end is valid.

The v3 importer fixtures record a 2 mm sideways gap, coincident ends with a 1° heading error, both errors together and an open-end control. Moving an unrelated straight enables Save. A blocked operation preserves the previous revision or export destination and the unsaved edit. Disconnecting and snapping the joint back together allows the original operation to succeed and the repaired result to reopen. Switching layouts clears the diagnostic. [Fixtures and desktop repair checks](../tests/test_track_inspection.py)

**Subsequent Preferences enhancement.** Set the maximum gap in mm or inches and the heading error in degrees. The defaults are 0.0001 mm and 0.000001°. Values at the limit pass. Changing display units preserves the physical threshold. [User controls](../README.md#edit-a-layout)

## Milestone 2. Lay and reuse sectional track

- **Browse and place.** Vertical category tabs and a hierarchical Type grid share filters with the placement controls. The grid stays beside the canvas. Dragging previews the track outline and eligible open ends. A successful free or snapped drop takes one undo step. Escape cancels, and click-to-place remains available. The PIKO walkthrough places 35213 twice and 35214 once, undoes the last drop and cancels another drag. The two earlier pieces remain, with the R3 family, scroll position and selection retained. Back restores focus to R3 and Home returns to the categories. [Placement and filter checks](../tests/test_sectional_workshop.py)
- **Preferences.** Layout units, grid visibility, preferred catalog view, startup scale and exclusions by brand or system persist. An excluded system still resolves when reopening a layout that uses it. [Preferences and restart checks](../tests/test_sectional_workshop.py)
- **Copy connected sections.** Same-plan and cross-plan paste allocate fresh instance IDs and preserve relative poses, internal indexed joints and complete profiles with their structures. The editor reports external joints and partial profiles omitted from the copy. One Undo removes the group, Redo restores it and a saved copy retains its connections. [Copy controls](../README.md#copy-connected-track) · [Group fixtures](../tests/test_milestone_two.py)
- **Count owned track and shortages.** Inventory is local, shared across plans and keyed by qualified part ID. In the restart walkthrough, three TOMIX 1047 sections on hand cover a plan requiring two. A second plan requiring five shows two missing. Both catalog backends reopen the plans with the same stock count. [Desktop inventory walkthrough](../tools/gnome/exercise_reuse.py)
- **TOMIX Fine Track.** Articles 1047 and 1048 add 140 mm and 280 mm slab straights. The joined pair was checked under both backends for endpoint positions, headings, route length and cross-backend reopen. Catalog revision `sectional-13` has 906 definitions across 42 system records. [Manufacturer evidence and connector convention](source-catalog-review.md#tomix-fine-track-slab-straights) · [Catalog manifest](../trackplanner/catalog-manifest.json)

## Milestone 3. Design a buildable board and route

- **Shape a board.** Generate a rectangular or track-following outline with a margin, add polygonal openings, adjust handles or coordinates, and measure edges. The combined example includes a 300 × 200 mm opening. [Board controls](construction-workshop.md#shape-the-board)
- **Draw flex.** Straight, signed circular and freehand curves retain their shape and tangents in a native plan. The editor reports true length and minimum radius and totals flex material by system. A 500 mm radius quarter-circle measures 785.398163 mm. [Flex controls](construction-workshop.md#draw-and-measure-flex)
- **Close a gap.** Preview a bounded search of up to four sectional pieces or a tangent flex fit. The preview accounts for occupied track and known endpoint heights. Accept a solution as one edit or discard it. The 254 mm fixture takes two Atlas S-127 straights. [Search limits and controls](construction-workshop.md#close-a-gap)
- **Design a helix.** Each turn has its own rise and grade profile. The two-turn example rises 100 mm per revolution at a radius of 500 mm. Its grade is 3.183099%, with 85 mm between the lower railhead and the upper deck underside. An 80 mm vehicle leaves 5 mm of clearance. The saved example reopens under either catalog backend with nine flex instances and eight joints. Construction geometry uses native storage. The v3 exporter flags unsupported geometry before writing. [Example and measurements](construction-workshop.md#reference-measurements) · [Native example](examples/helix-board.trackplan) · [Desktop and restart checks](../tests/test_construction_desktop.py)

## Recorded verification

| Checkout | Offscreen SQLite / JSON | Desktop or installed check |
| --- | --- | --- |
| Milestone 1 frozen candidate | 66 / 66 tests passed on each backend | Upgraded from 0.8.1. Both installed backends reopened the same nine-part plan and passed five UI checks each. Six traces recorded zero IP socket attempts. [Qualification and trace results](releases/0.9.0-rc.1.md#package-and-qualification) |
| Milestone 2 development | 78 / 78 tests passed on each backend | 18 Wayland tests passed. Separate SQLite and JSON launches reproduced the two saved plans’ shortages. [Sectional workshop checks](../tests/test_sectional_workshop.py) |
| Milestone 3 development | 91 / 91 tests passed on each backend | 22 Wayland tests passed at 133⅓% scaling, including construction and earlier workflow checks. [Construction walkthrough](../tests/test_construction_desktop.py) |
