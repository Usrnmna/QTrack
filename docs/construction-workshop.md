# Design a board and route

Open the [two-turn helix example](examples/helix-board.trackplan) in the development checkout. It has a 300 × 200 mm board opening, two ascending turns and a clockwise flex exit. Choose **File → Create editable local copy** to try the controls. Use **Save to library** or **Save native copy as…** to retain the construction geometry. The frozen 0.9.0-rc.1 predates these tools.

## Shape the board

Open **Edit → Shape board…**, enter the margin from the trackbed edge, choose **Follow trackbeds** or **Rectangle**, then **Generate outline**. A track-following outline can form a narrow neck between wider areas. Separate islands need a larger margin or a rectangular board. Existing openings must fit within the new perimeter and clear the buffered trackbeds.

Choose **Add opening** and enter its corners in perimeter order, one X, Y pair per line. The final edge closes automatically. **Preview** checks the contours and shows the width, height and perimeter. Select a coordinate row to highlight and measure its outgoing edge. Drag a square handle to move a corner, or change its coordinates and preview again. Openings must be strictly inside the board and separate from one another. **OK** applies the board as one edit. **Escape** discards the draft.

![Board preview with a rectangular opening, its corner handles and measured edge](images/board-opening.png)

## Draw and measure flex

Choose **Edit → Draw flex track…**, select a track system and enter the start position and rotation. **Straight** takes a length. **Radius and angle** takes a centerline radius and a signed sweep. Positive angles curve left from the direction of travel. **Freehand** takes two tangent handles and an endpoint in coordinates relative to the start, before rotation. Drag the handles in the preview or enter their coordinates. Each preview reports the centerline length, tightest radius and outward connector headings.

Choose **OK**, then use **Snap and join** in the layout editor. Connector 0 is the start. Connector 1 is the end. **Edit → Edit selected flex…** reopens the shape. Disconnect an end before reshaping it if that end must move or change direction. **View → Measure track…** follows the same path. **View → Parts list** totals flex material by track system in the selected unit. Sectional stock remains counted by article.

![Freehand curve preview with draggable tangent handles and its length and tightest radius](images/freehand-flex.png)

## Close a gap

Open **Edit → Close track gap…** and select two compatible open connectors. **Preview** searches the first connector’s track system for a fit using up to four straight or curved sectional pieces and 20,000 distinct poses. It checks proposed trackbeds against placed track in plan view. Known, conflicting endpoint elevations block the proposal. Unknown railhead heights are shown in the preview. The search uses the editor’s joining precision independently of the Save and Export warning preferences.

Select **Allow flex if sectional pieces do not fit** to try a cubic section tangent to both ends. Inspect the proposed pieces, positions, headings and flex measurements. Choose **OK** to add the pieces and joints in one Undo step. A failed search leaves the existing layout and its save point intact. A bounded search can leave a gap unresolved.

![Gap preview identifying the two Atlas sections and the connectors that close the gap](images/sectional-closure.png)

## Design a ramp or helix

For a ramp, open **View → Elevation workshop → Add profile…**, choose a direction and connected sections, and enter the endpoint heights. For a helix, choose **Design helix…** in the same workshop. Select the track system, entry point, centerline radius, number of revolutions, entry height and signed rise per revolution. The entry travels along +X. Each turn comprises four joined flex arcs and has its own profile.

Enter the upper railhead-to-underside distance to calculate the space above the adjacent lower railhead. Enter the vehicle height to calculate the remaining margin. A blank underside distance leaves clearance unknown. A blank vehicle height leaves the margin unknown. After saving, select an upper turn in the workshop to inspect its deck and clearance along the lower sections.

![Helix preview showing a 500 mm radius, 100 mm rise per turn, 85 mm clearance and 5 mm vehicle margin](images/helix-design.png)

## Reference measurements

World lengths below are in millimeters. The fixture checks allow 0.001 mm for lengths and clearances, 0.000001° for headings, and 0.0001 percentage point for grade.

| Fixture | Expected geometry |
| --- | --- |
| Board opening | A 300 × 200 rectangle has a 1,000 perimeter. In the combined example it spans X = −150 to +150 and Y = 400 to 600. |
| Trackbed offset | A 500 radius quarter-circle with 8 half-bed width and 25 board margin reaches X = 533. A 16-wide straight with 10 margin on either side gives a 36-wide neck. |
| Circular flex | A +90° arc of radius 500 from the origin ends at (500, 500). Its length is 250π, or 785.398163, with outward headings 180° and 90°. The combined example uses the clockwise counterpart to leave the helix, ending at (500, −500) with exit heading 270°. |
| Freehand flex | The parabola (300t, 150t²) has length 344.338072 and minimum radius 300. |
| Sectional and flex closures | A 254 gap between opposing Atlas ends takes two S-127 straights. Offsetting the destination sideways by 10 gives a cubic length of 254.236116 and minimum radius of 1,076.933333. |
| Two-turn helix | Radius 500, rise 100 per revolution. Run per turn = 1000π = 3,141.592654. Grade = +3.183099%. Railhead heights progress 0 → 100 → 200. With the upper underside 15 below its railhead, clearance is 85. An 80-high vehicle leaves 5 margin. |

The combined native example has nine flex instances and eight indexed joints. The restart check opens the library revision and native copy under the other catalog backend, reshapes the joined exit, and undoes that edit. The existing Garden overpass retains its 90 mm transverse clearance. [Portable fixtures](../tests/test_buildable.py) · [Desktop and restart walkthrough](../tests/test_construction_desktop.py) · [Garden overpass](elevation-workshop.md)

The optional [room survey and cut-list example](offline-references.md#read-the-room-and-cut-list) uses the current board outline to calculate finished framing lengths and the clear aisle beside a cabinet.
