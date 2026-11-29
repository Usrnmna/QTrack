# Plan grades, supports and bridge clearance

Open the [Garden overpass example](examples/garden-overpass.trackplan) and choose **View → Elevation workshop**. The plan highlights the selected rail route in teal. Its side view shows railhead height in green, structures in ochre, and the crossing track and clearance in blue. The side view exaggerates height. To change the example, choose **File → Create editable local copy**.

![Installed Qt elevation workshop showing a bridge, its pier, the lower track, and the grade changes on the two approaches](images/elevation-workshop.png)

## Set the railhead profile

1. In an editable layout, select the starting track on the canvas and open **View → Elevation workshop → Add profile…**. Name the route and select the travel direction using its entry and exit connector numbers. Use **Add section** for each section. After the first section the menu offers only continuations through the saved joint. On a turnout, choose the desired branch. A diamond offers its two through paths.
2. Enter start and end railhead heights relative to the same board datum. Positive grade climbs in the selected direction. The workshop reports signed percent grade, total rise, horizontal centerline run and either millimeters per meter or inches per foot. A curve contributes its arc length. In the example, rising from 96 to 120 mm over two 600 mm straights gives **+2%**, or **≈15/64 in per ft**. The east approach is **−2%**.
3. Use a separate profile for a change in grade or a level deck. Give shared rail ends the same height. The workshop reports adjoining gradients at the start and end. Reserve sections for transitions when planning a vertical easement. Each profile has a constant grade. A loop that returns to a fixed endpoint at another height is rejected.
4. Choose the existing **Units** control to switch between mm, cm, m, in and ft. The grade percentage and saved geometry stay constant. Dimensions accept explicit units such as `1 ft 6 in`. Changes to routes and structures support Undo and Redo.

## Place the structures

Select a profile, then **Add structure…**. Distance from route start is measured along the rails. Width is measured across the route. The structure follows the track when its connected group moves. **Edit structure…** changes a selected structure. **Remove profile** also removes its structures and can be undone.

| Structure | Inputs and result |
| --- | --- |
| Riser | Enter station, footprint width, base elevation and the railhead-to-contact distance, including any supported roadbed. Required height equals railhead height minus contact distance minus base. Set minimum and maximum equal for a fixed-height support. A missing maximum leaves the upper limit unknown. |
| Pier | Under a bridge or elevated platform the contact is its underside. An unknown thickness or multiple overlapping candidate decks gives unknown contact. A pier outside a deck span uses its entered railhead-to-contact distance. Place multiple piers at their support stations. |
| Elevated platform | Enter start station, span, width, railhead-to-top distance and deck thickness. Use equal railhead heights for a level baseboard or platform. Its plan footprint follows the route. |
| Station platform | Enter fixed top elevation and lateral offset. Positive offset is left when facing the direction of travel. The lateral margin equals the centerline-to-near-edge distance minus the supplied vehicle half-width. |
| Bridge | Enter station, span, deck width, railhead-to-deck-top distance and optional thickness. At a transverse crossing, clearance equals bridge underside minus lower railhead. The margin subtracts the required vehicle height. Leave an unknown measurement blank. A bridge contributes no electrical joint. |
| Bridge with rail | Cover one complete placed rail section. The carried track retains its qualified catalog ID, connectors, gauge and circuit. The structure adds its footprint and measurements to that section. |

**Reuse measured support** offers existing dimensions from the project for the selected riser or pier type when their known height range includes the required contact height. Custom measurements are available for new hardware. The example includes a 90 mm fixed riser that fits and a pier whose 89 mm maximum falls 1 mm short.

## Read a clearance

The example deck carries a railhead at 120 mm. Subtracting 5 mm of roadbed and 15 mm of deck places its underside at 100 mm. The lower railhead is at 10 mm, leaving **90 mm** of clearance, or **≈3 35/64 in**. For an 85 mm vehicle envelope the margin is **+5 mm**. Raising the envelope to 95 mm produces **−5 mm** and an insufficient-clearance result.

Clearance is evaluated at transverse centerline crossings within the bridge span. In the development checkout, overlapping straight sections and matching sampled curves also report the smallest clearance along each covered section. Each turn of a helix uses distinct track instances and a separate railhead profile. At a joined endpoint the two profiles must agree. [Design and inspect a helix](construction-workshop.md#design-a-ramp-or-helix) Curved crossing locations use the catalog's at-most-one-degree plan segments. A lower route without a profile has unknown height. Missing deck thickness or vehicle height leaves the corresponding measurement or margin unknown. Lateral encroachment away from a transverse crossing, continuous vertical easements, rolling-stock overhang and physical load capacity require separate assessment. Product-specific limits come from the dimensions entered for the layout.

## Save and exchange

**Save to library** and **File → Save native copy as…** preserve elevations, structure dimensions and route identities. Use `.trackplan` for a portable native copy. For a sectional layout without openings, **Export 2D .trackapp as…** asks for confirmation and writes hosted-compatible v3 track, joints and boundary. **Recover original to file…** retrieves the original imported bytes. Viewing the side profile or switching catalog tabs does not create an edit.

## Review and reproduce

- [Portable routes and clearance](../trackplanner/elevation.py) — `directed_paths`, `validate`, `support_height`, `crossings` and `footprint`. [Centerline construction](../trackplanner/catalog.py) — `_rail_path`. [Geometry and native persistence tests](../tests/test_elevation.py).
- [Qt workshop](../trackplanner/profile_panel.py) — `ElevationPanel`, `ProfileDialog`, `StructureDialog` and `SideView`. [Canvas](../trackplanner/canvas.py) paints the deck and its upper rails over the lower route. [Qt rendering regression](../tests/test_desktop.py).
- [Installed GNOME driver](../tools/gnome/exercise_elevation.py) — `exercise_elevation` creates the example through the production forms. The second process opens the saved library profile through the JSON catalog after the disposable 2D source has been removed. [Measurements, bundle and trace hashes](evidence/elevation-workshop.json).

Run both catalog modes and the installed check from the checkout with the 0.7.0 and 0.8.0 Ubuntu bundles in `dist/`.

```sh
QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests -q
TRACKPLANNER_CATALOG=file QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests -q
bash tools/gnome/verify_installed.sh elevation
```

The verified 0.8.0 package ran on Ubuntu 26.04.1 LTS, GNOME Shell 50.1, Qt/PySide6 6.12.0, Wayland on DP-1 at 133⅓%. The first process created the four profiles, placed five structures, checked a measured riser against its height range, changed an 85 mm vehicle envelope to 95 mm, and undid that change. It selected PIKO 35225 in the thumbnail gallery and retained that part and its connector context in the catalog list. The second process recovered the plan and the preferred catalog tab. Both installed launches recorded zero IP socket attempts, listeners and detected browser engines. Desktop IPC used Unix-domain sockets. The combined portable and Qt suite passed all 48 tests with each catalog backend. The two authoring-record tests also passed.
