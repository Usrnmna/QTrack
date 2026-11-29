# Check track geometry and export a plan image

## Locate a geometry finding

Open **View → Geometry checks…** in an editable or read-only plan. Select a finding and choose **Locate**, or activate its row with Enter. The canvas centers an orange ring on the affected location. The list shows the placed part IDs. For a connector finding, `5[0] ↔ 6[1]` means connector 0 on part 5 and connector 1 on part 6.

| Finding | What to inspect |
| --- | --- |
| Trackbed extends past board edge | The marked portion of the trackbed lies outside the outer contour. Move the track or reshape the board. |
| Trackbed enters opening | The filled footprint enters the numbered opening. Check the full width of the trackbed when adjusting the opening or the track. |
| Duplicate track at the same pose | The listed instances use the same article, position, rotation and flex shape, if applicable. Inspect the overlapping instances by their IDs in the layout editor. |
| Coincident compatible ends are unjoined | Facing free ends coincide within the editor’s alignment tolerances. Leave a deliberate break in place, or use **Snap and join** on the listed ends. |
| Abutting incompatible ends need a transition | The ends meet, but their catalog systems have different planning interfaces. Check the scale, gauge, rail count, power system and connector profile before adjusting the layout. |

![Located missing transition between Kato connector 1[0] and Minitrix connector 2[1] on the template board](images/transition-finding.png)

Use **Ignore** to hide one cause during this layout session. **Run again** retains it across unrelated edits. Moving an affected section, repairing the joint or reopening a layout allows the issue to be reported again. The list groups duplicate reports at an identical footprint or break and identifies the affected instances. Edge and opening findings give the affected area and its zero-area limit. Abutting ends show the gap, heading error and alignment limits. An isolated open siding end is valid.

To try a repair, open the [missing-transition fixture](../tests/fixtures/missing-transition.trackplan) and choose **File → Create editable local copy**. Kato connector 1[0] abuts Minitrix connector 2[1] at x = 190 mm. Move part 2 to x = 277 mm. Drag Kato **20-045**, connector 0, onto the open Kato end. Run the checks again, locate the remaining unjoined ends and choose **Snap and join** for adapter connector 1 and Minitrix connector 1. The two other free ends remain open. **Fit to view** restores the whole board after locating an issue.

**Precision settings…** adds optional limits for flex and fixed accessory placement. **File → Export full-size tiled PDF…** prints the same board and opening across two A4 sheets. [Precision criteria and fixtures](precision-checks.md) · [Tiled template and assembly](tiled-template.md)

## Export the whole plan as PNG

Open **File → Export whole plan as PNG…** from a read-only or editable layout. Enter the image width and height in pixels. Each dimension accepts 64–8192 px and defaults to 1600 × 1000 px. The preview updates with the selected dimensions. Choose **Export PNG…**, then select a local destination.

![Whole-plan PNG preview at 800 by 400 pixels showing the board, its opening and the separate straight outside the right edge](images/whole-plan-png.png)

The renderer centers the board, track and modeled elevation structures on white. It uses the same scale on both axes, reserves 24 px for the fit margin on each side and centers any extra space along the other axis. Board openings retain their contrasting fill. The image uses the full layout bounds regardless of pan or zoom. Selection labels, the measurement grid and finding markers belong to the interactive view. Saving or canceling an image leaves the current camera, track and undo history intact.

## Verification fixtures

Six focused tests exercise both the geometric calculations and the desktop controls. Each positive fixture produced one finding. Selecting **Locate**, correcting the pose or joining the indicated ends and rerunning cleared each one. Separate controls covered a 12-piece closed PIKO loop, an open turnout siding and an Atlas diamond crossing. An opening fully enclosed by a bed and a concave board edge both reported an intrusion. A bed tangent to the board edge passed. [Geometry and PNG fixtures](../tests/test_plan_inspection.py)

The two-part PNG fixture has a 1.0 × 0.6 m board, a 240 × 90 mm opening, one 127 mm straight on the board and another entirely beyond the right edge. Its rightmost endpoint is at x = 0.8635 m. The walkthrough exported after panning and zooming the outlying straight offscreen. GNOME Image Viewer opened the resulting PNG. Independent GdkPixbuf decoding confirmed **800 × 400 px**, white margins, a filled opening and trackbed pixels near both ends of the outlying straight. The Wayland walkthrough ran at 133⅓% display scaling. The editable and read-only export tests checked the previous camera and undo state after cancellation and export.
