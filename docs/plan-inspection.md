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

![Five geometry findings with the outer-edge violation selected and an orange ring on the overhanging trackbed of part 1](images/plan-geometry-checks.png)

In an editable plan, correct the cause and choose **Run again**. Changing the layout clears stale results. An intentional siding with an isolated open end is valid. The checker never creates a joint. **Fit to view** returns from a located finding to the whole layout. For a read-only file, choose **File → Create editable local copy** before making corrections.

## Export the whole plan as PNG

Open **File → Export whole plan as PNG…** from a read-only or editable layout. Enter the image width and height in pixels. Each dimension accepts 64–8192 px and defaults to 1600 × 1000 px. The preview updates with the selected dimensions. Choose **Export PNG…**, then select a local destination.

![Whole-plan PNG preview at 800 by 400 pixels showing the board, its opening and the separate straight outside the right edge](images/whole-plan-png.png)

The renderer centers the board, track and modeled elevation structures on white. It uses the same scale on both axes, reserves 24 px for the fit margin on each side and centers any extra space along the other axis. Board openings retain their contrasting fill. The image uses the full layout bounds regardless of pan or zoom. Selection labels, the measurement grid and finding markers belong to the interactive view. Saving or canceling an image leaves the current camera, track and undo history intact.

## Verification fixtures

Six focused tests exercise both the geometric calculations and the desktop controls. Each positive fixture produced one finding. Selecting **Locate**, correcting the pose or joining the indicated ends and rerunning cleared each one. Separate controls covered a 12-piece closed PIKO loop, an open turnout siding and an Atlas diamond crossing. An opening fully enclosed by a bed and a concave board edge both reported an intrusion. A bed tangent to the board edge passed. [Geometry and PNG fixtures](../tests/test_plan_inspection.py)

The two-part PNG fixture has a 1.0 × 0.6 m board, a 240 × 90 mm opening, one 127 mm straight on the board and another entirely beyond the right edge. Its rightmost endpoint is at x = 0.8635 m. The walkthrough exported after panning and zooming the outlying straight offscreen. GNOME Image Viewer opened the resulting PNG. Independent GdkPixbuf decoding confirmed **800 × 400 px**, white margins, a filled opening and trackbed pixels near both ends of the outlying straight. The Wayland walkthrough ran at 133⅓% display scaling. The editable and read-only export tests checked the previous camera and undo state after cancellation and export.
