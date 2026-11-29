# Track labels, pinned measurements and tracing images

## Label a connector and keep a measurement on the plan

1. Open an editable layout. For a library entry, choose **Edit → Edit library plan**. For a standalone file, choose **File → Create editable local copy**.
2. Choose **Edit → Track labels and pins…**. Select the section ID and connector, enter a label and choose **Add label**. The leader follows that connector as the section moves or rotates.
3. Choose **View → Measure track…**. Select a section and direction, then choose **Add section**. At a turnout, choose the leg ending at the desired exit. Further choices follow the saved joint at that exit.
4. Choose **Pin straight-line** for the distance between the two ends, **Pin along track** for the centerline length, or both. On the canvas, the dashed brown line marks the chord and the solid green line follows the chosen rail path. Select a toolbar **Units** setting to redisplay both values.
5. Choose **File → Save to library** to save the working revision, or **Save native copy as…** to write a portable project. To remove a pin or label, select it under **Edit → Track labels and pins…** and choose **Remove selected**. Remove a pin before disconnecting one of its route joints, and remove associated labels and pins before deleting an annotated section.

![Reopened plan in inches with the label at the diverging turnout exit and both distance lines drawn over the moved sections](images/anchored-measurements.png)

### Checked turnout geometry

The fixture joins Atlas 127 mm straight section 2 to turnout 1. The route traverses section 2 from connector 1 to 0 and turnout 1 from connector 0 to diverging exit 2. The label **Siding entrance** follows turnout connector 2. The desktop walkthrough set the turnout center to (20, 64) mm and its angle to 90°, moved the joined approach with it, saved and reopened. The exit moved from (61.41, 16.44) mm to **(3.56, 125.41) mm**. [Turnout fixture](../tests/fixtures/annotated-turnout.trackapp)

| Pinned distance | Independent calculation | Displayed in millimeters | Displayed in inches |
| --- | --- | ---: | ---: |
| Straight-line | Chord with a 251.91 mm horizontal span and a 16.44 mm vertical span before rotation | 252.4459 mm | ≈9 15/16 in |
| Along track | 127 mm approach + 18 mm turnout lead + 15° arc at 345.88 mm radius + distance from the analytical arc end to the traced exit tangent + exit tangent length | 253.5566 mm | ≈9 63/64 in |

The saved route retained both directed legs. Both values matched the independently calculated meter lengths to ten decimal places before the move and remained equal within the reopen test tolerance. [Atlas geometry](../catalog/parts/n-atlas-c80.toml) · [Desktop and native-record tests](../tests/test_editor_annotations.py)

## Align a local image for tracing

1. In an editable layout, choose **Edit → Trace reference image… → Choose image…**. Select a PNG or JPEG. For a reference document, first export the page to one of these image formats.
2. Click two recognizable points on the preview and enter their real-world separation in **Known distance**. A third click starts a new pair. Wider spacing between the points reduces the effect of pointer rounding on the scale.
3. Set **Top-left board X** and **Top-left board Y** to the board position of the image’s upper-left corner. Set **Counterclockwise rotation** to the desired board angle. The default corner uses the board’s minimum X and maximum Y.
4. Choose **Apply tracing** and check the image against the board and track. Reopen the same dialog to adjust or remove the tracing. Save the revision or a native copy to keep the image with the plan.

One tracing image travels inside the native project as a normalized PNG. Its source basename, two image points, known distance, board coordinates and rotation travel with it. The input and embedded PNG must each fit within 4 MiB, the raster may contain up to four million pixels, and the complete native file must fit within the existing 8 MiB plan limit. [Native records](files-and-data.md#annotations-tracing-and-locks)

![Relocated benchwork image aligned inside the green board perimeter, with the track and indexed joint drawn over the tracing](images/relocated-tracing.png)

### Relocation check

The 160 × 80 px benchwork drawing has calibration marks at (10, 10) and (40, 50) px. Their separation is 50 px. A known distance of 150 mm therefore gives **3 mm/px**. The walkthrough placed the upper-left corner at (190, −120) mm and rotated the drawing 180°. The test checked the pointer-derived scale within 0.04 mm/px and verified the position 100 pixels along the image’s X axis within 4 mm. [Benchwork drawing](../tests/fixtures/benchwork-survey.png)

On GNOME Wayland, the walkthrough saved the library revision, deleted the external PNG, exported the native copy, moved the copy to another directory and opened it through the file chooser in a window with an empty library. The reopened image retained its dimensions, sample color, alignment and scale. A canvas pixel at the expected board location confirmed the underlay rendered. A separate QTrack process then reopened the relocated file with another fresh profile and reproduced the same image dimensions and calibration. All four focused tests passed on Wayland and with Qt’s offscreen platform.

The relocation check ran on one Ubuntu host. Opening the transferred native file on a second physical machine with its own QTrack installation remains unverified.
