# Print a full-size track template

Open a plan and choose **File → Export full-size tiled PDF…**. Select a local destination. The export draws the board outline, openings, individual trackbed outlines and rails at their model dimensions. Track outside the board is included. A read-only plan can be exported directly. The current display unit, pan, zoom and screen scaling do not set the print scale.

## Assemble the sheets

1. Open the PDF in a viewer. Select **A4 portrait**, **Actual size** or **100%**, **one page per sheet**, and single-sided printing. Disable fit, shrink and printer scaling.
2. Print one sheet and measure between the centres of the ticks on the **100 mm** bar. Correct the print settings if the measured length differs.
3. Arrange the numbered sheets from left to right in each row, starting with row 1 at the top. Each step advances 180 mm horizontally or 260 mm vertically. The drawing repeats 4 mm past either side of each join.
4. Trim the blank margin from one sheet at a time. Cut along the line between the two crosses on its mating edge. Place it over the untrimmed neighbouring sheet and align both pairs of crosshairs. The rail and board lines should meet through the overlap. Tape the aligned sheets together.
5. For the example below, measure between the two vertical sides of the rectangular opening after joining the sheets. The expected width is **100 mm** across the seam. [Two-sheet A4 PDF](examples/transition-template-a4.pdf) · [Open the example layout](../tests/fixtures/transition-template.trackplan)

![Two A4 sheets numbered left to right. The rails, board outline and rectangular opening cross the join between the matching registration crosses. Both sheets carry a 100 mm scale bar.](images/full-size-template.png)

## Digital measurements

The example board is 350 × 240 mm. Its three joined N-gauge sections run east from x = 128 to 302 mm at y = 130 mm. The opening runs from x = 125 to 225 mm and y = 50 to 80 mm. With the board's southwest corner at (0, 0), the first vertical tile boundary falls at x = 175 mm, bisecting the opening. [Shared placement and reopen fixture](../tests/test_catalog_interfaces.py) · [PDF verification tests](../tests/test_tiled_pdf.py)

| Measurement | Expected | Exported PDF |
| --- | --- | --- |
| Sheets and order | Two A4 pages, left then right | Row 1, columns 1 and 2. Poppler reports 595 × 842 pt on each page, the Qt writer's whole-point A4 page box (209.90 × 297.04 mm). |
| Footer calibration bar | 100 mm | Poppler's extracted vector spans 283.4649 pt, or 100.0001 mm. At 254 dpi the two tick centres were 1,000 pixels apart on each page, equivalent to 100.0 mm. |
| Opening across assembled sheet coordinates | 100 mm | At 254 dpi its left side was at x = 1,449.5 px on sheet 1 and its right side at 649.5 px on sheet 2. Adding the 1,800 px column advance gives 1,000 px, or 100.0 mm. |
| Rail and opening edges through the overlap | Same position on both sheets | At the seam the rail strokes landed on the same raster rows at 127.4 and 136.4 mm from the top. Both opening edges matched across the join at 181.95 and 211.95 mm. Sampling resolution was 0.1 mm per pixel. |

Poppler produced identical page images at 254 dpi from exports made at 100% and 133⅓% Qt display scaling. The File menu tests also compared exports after changes in camera position, zoom and display units. A second fixture placed track beyond a narrower board and extended the board south. It produced four sheets numbered across the first row and then across the second.

## Paper measurement

Physical qualification is pending. CUPS listed two idle print queues and no default printer. The verification session had no physical access to align the sheets and measure the assembled opening with a ruler. No print job was submitted.
