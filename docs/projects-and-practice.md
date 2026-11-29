# Library projects and offline practice

## Find, copy and restore projects

Open **Library** on the toolbar. Search matches any part of a project name, regardless of case. **Imported** shows projects created by importing files. **Created locally** includes new layouts, saved exercises and duplicates. **All projects** shows both groups. Choose **Name (A–Z)**, **Newest first** or **Most parts** to order the results. Newest first uses the order in which projects entered the library.

Select a project and choose **Duplicate** to make an independent copy of its last explicitly saved layout. The copy appears selected in the library. The current canvas stays open, including any unsaved edits. Choose **Reopen**, then **Edit library plan** to work on the copy. **Save to library** writes subsequent changes under the copy’s own project ID. **Recover original to file…** on the copy returns its starting snapshot. On an imported source project, it returns the original import bytes.

**Move to Trash** moves the entire selected project. If its open canvas has unsaved edits, the editor offers Save, Discard and Cancel. Choose **Trash** in the library filter, select the project and choose **Restore**. Return to **All projects** to reopen it. The restored project retains its original ID, name, saved working layout and recovery bytes. Its original source path remains protected from accidental export overwrites throughout.

![Library dock filtered to Trash with the imported Atlas plan selected and Restore available](images/library-trash.png)

## Practice with an editable example

Press **F1** or choose **Help → Guided practice**. Select a layout and choose **Open exercise**. Each example starts as a fresh editable plan. **Save to library** keeps a personal copy. The blank startup board and catalog remain available independently of the examples.

Use **Fit to view** (**F**) to frame the example, then **View → Measure track…**. Choose each section by its instance number and connector direction. Click **Add section** after each choice. After the first leg, the chooser lists the connected continuations. Compare the **Along track** reading with the target in the guide, choose **Close**, then **Save to library** (**Ctrl+S** on Linux).

| Exercise | Sections and route | Expected and observed, English (US) | Expected and observed, French (France) |
| --- | --- | ---: | ---: |
| Oval | Closed oval with 14 sections and 14 joints. Measure section 2 from 0 → 1, one 30° Atlas curve of radius 247.65 mm. | 129.6692 mm | ≈5 7/64 in |
| Station | Three joined straight sections beside a platform. Measure sections 1 and 2 from 0 → 1 on each. | 254 mm | 10 in |
| Board with a siding | Four sections and three joints. Follow section 1 from 0 → 1, the turnout (2) from 0 → 2, then section 4 from 0 → 1. | 380.5566 mm | ≈14 63/64 in |

![French practice instructions for the oval beside its fitted track, with the toolbar set to inches](images/practice-oval.png)

The Qt display locale selects English or French for exercise instructions and the associated commands. **Help → Editor commands…** also lists placement gestures, Save, measurement, Undo and Redo with their current shortcuts. The units toolbar applies to the route dialog and the guide. French uses the same catalog article names, connector indices and unit symbols.

![French route dialog showing the three successive sections, turnout exit 2 and the measured distance in inches](images/practice-siding-measure.png)

## Desktop verification

Three automated Qt walkthroughs ran on GNOME Wayland against the development checkout in isolated profiles. The English and French walkthroughs each opened the command help and followed all three exercises, including F1, F, the live route chooser and Ctrl+S. Each saved three distinct library entries. The expected curve length uses radius times angle in radians. The station uses two 127 mm straights. The siding includes two 127 mm straights, the turnout lead, arc, short transition to the rounded drawing point and exit tangent. [Packaged layouts](../trackplanner/practice-layouts.json) · [Walkthrough and independent expected values](../tests/test_projects_practice.py)

The library walkthrough imported the two-section Atlas fixture and saved the second section at X = 250 mm. It then moved that section to X = 330 mm without saving. Duplicate opened with X = 250 mm under a new ID. Saving an edit to X = 400 mm in the copy left the source at X = 250 mm. After Trash and Restore, the source reopened at X = 250 mm with the same joint and project ID. The Recover Original dialog wrote a file identical to all 277 input bytes. [Imported Atlas fixture](../tests/fixtures/atlas-pair.trackapp)
