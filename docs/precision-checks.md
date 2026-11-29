# Check reverse curves, flex radius and fixed footprints

Open **View → Geometry checks…**. Select a finding and choose **Locate**, or press Enter on the row, to see the affected joint, tightest point or obstruction. **Precision settings…** accepts an optional minimum flex radius and any number of named backdrop or fixed turntable footprints. Choose **OK** to check the current plan with those inputs. The inputs belong to the current layout session and clear when another layout opens. [Geometry findings and Ignore](plan-inspection.md#locate-a-geometry-finding)

![Precision settings with a named backdrop, board coordinates, dimensions and trackbed clearance](images/precision-settings.png)

## S-curves

QTrack flags a change from left-hand curvature to right-hand curvature or vice versa on a continuous rail route without a separating straight. At a joint, the check examines the available routes through the connected physical ends. The marker lies at the joint and lists both indexed connectors. On a native freehand cubic, the marker lies at the internal inflection. The warning describes the track geometry. No rolling-stock-specific straight-length or radius threshold applies to this rule.

For a directed curve with position vector **p**, signed curvature is the planar cross product of its velocity and acceleration divided by speed cubed. For a catalog arc the tangent and adjacent chord determine its hand. Known arc distances distinguish curved spans from straight turnout leads. Independently traced polylines have no measured radius between stations, so small variations in their internal chord headings cannot establish a reversal. For a cubic, QTrack finds sign-changing roots of the curvature numerator. A change in travel direction reverses both signs at an S-curve and preserves the location.

## Flex radius

Enter the minimum radius required by the vehicle specification or the layout design. A blank field skips this comparison. **Locate** marks the greatest-curvature point on a freehand section or midspan on a constant-radius arc. A straight has infinite bend radius. A measurement exactly equal to the minimum passes.

Measurements use the plan’s display unit. Inches show the nearest 1/64 in, with **≈** for a rounded reading. The comparison uses the underlying metres, so a value and limit that display alike can still differ. [Flex construction and reference measurements](construction-workshop.md#reference-measurements)

## Fixed footprints

Choose **Add backdrop** for a rectangular panel or **Add turntable** for a circular reservation. Give each a unique name. Enter center X and Y in board coordinates. The backdrop length runs along +X at 0° and rotates counterclockwise. Its thickness is the dimension perpendicular to its face in plan view. For a turntable, enter the reserved outer diameter, including any approaches that require space. The check assumes an on-board footprint. Check the turntable position before cutting its installation hole.

Enter the required shortest horizontal distance between the footprint and the outside of a trackbed in **Min. track gap**. This is a layout-specific clearance. Zero permits edge contact. Overlapping interiors, an overhanging footprint, an existing board opening under the footprint, or another intersecting fixed footprint each produce a finding. A blank diameter, length, thickness or clearance produces a named **Unknown** result. Known dimensions still support independent checks such as footprint overlap when the clearance is missing.

The reservations describe space for construction. Approach alignment, operational routes, vertical installation depth, side-mounted brackets and vehicle swept clearance require separate evidence. For example, FLEISCHMANN specifies **465 mm** as the circular outer diameter including connections, **340 mm** as the installation opening and **30 mm** as the depth for article 665201. Only the first of these describes the envelope checked here. [FLEISCHMANN 665201 installation dimensions](https://www.fleischmann.de/fen/products/tracks/h0-profi-track/665201-electrically-operated-turntable-for-3-rail-ac-system.html)

![The findings panel locates a 7.5 mm backdrop-to-trackbed gap against a 20 mm requirement](images/footprint-clearance.png)

## Reference fixtures

| Fixture | Expected outcome |
| --- | --- |
| Two Atlas C-248-30 curves joined 1 to 1 | One reversal at 1[1] ↔ 2[1], approximately (8.438469, 64.096537) mm. Reversing the path directions and joint order produces the same finding. A 1-to-0 continuation has the same hand. Inserting a 127 mm straight separates the opposite curves. |
| Symmetric cubic with local control points (100, 50), (200, −50), (300, 0) mm | Inflection at local (150, 0) mm. Rotating 90° about (200, 100) mm puts the marker at (200, 250) mm. |
| Freehand parabola (300t, 150t²) mm | Minimum radius 300 mm at the start. A 300 mm limit passes. A 300.000001 mm limit produces a warning at the placed origin. Constant-radius arcs also exercise the representable values immediately below and above 300 mm. |
| Model Railway Solutions 1 ft plywood panel, 6 mm thick | The 304.8 × 6 mm panel centered 30 mm from an Atlas 16 mm bed centerline has a 19 mm edge gap. A fixture requirement of 20 mm fails. At 35 mm center separation the gap increases to 24 mm and passes. [Panel dimensions](https://www.modelrailwaysolutions.co.uk/collections/backscenes/products/1ft-long-6mm-plywood-backscene) |
| FLEISCHMANN 465 mm envelope | With an Atlas 16 mm trackbed centerline 270 mm from the pivot, the gap is 270 − 232.5 − 8 = 29.5 mm. A 30 mm fixture requirement fails and 29 mm passes. Omitting the outer diameter produces an unknown-diameter finding. |
| Joined Kato layout in the screenshots | The 100 × 6 mm panel centered at (159, 153) mm leaves 7.5 mm to the 25 mm trackbed, below the fixture's 20 mm requirement. |

The 20, 29 and 30 mm clearance settings are fixture design requirements. The product sources establish the footprint dimensions. [Executable precision fixtures](../tests/test_precision_geometry.py)
