# PECO No. 5 and TOMIX three-way turnout measurements

Catalog revision `sectional-9` adds four nominal planning definitions. Coordinates below are in millimeters from the mating rail center at the throat. Forward follows the through tangent and positive lateral is left when facing the exits. Each exit connects to the throat by one reversible route. There is no direct exit-to-exit route. [Article ledger](evidence/catalog-article-ledger.csv) · [Remaining turnout work](turnout-drawing-review.md#remaining-work)

| Article | Through exit | First diverging exit (forward, lateral, heading) | Second diverging exit |
| --- | --- | --- | --- |
| PECO SL-8351, right | (209.8, 0) | (210.06, −25.45, −11.47°) | — |
| PECO SL-8352, left | (209.8, 0) | (210.06, +25.45, +11.47°) | — |
| TOMIX 1261, PRL | (140, 0) | R541 (140.02, −18.43, −15°) | R280 (140.02, +18.43, +15°) |
| TOMIX 1262, PLR | (140, 0) | R541 (140.02, +18.43, +15°) | R280 (140.02, −18.43, −15°) |

## PECO SL-8351 and SL-8352

The single-page template depicts and labels both hands. The through dimension on the sheet is 209.8 mm. The individual product listings give 211 mm, a nominal radius of 660 mm and an angle of 11.4°. Fitting a single R660 arc and straight tangents to the measured branch endpoint misses the rail-center trace by up to 0.77 mm. QTrack uses a measured polyline for this turnout. [PECO plan sheet](https://peco-uk.com/products/sl-8351-sl-8352-plan-sheet) · [SL-8351 specification](https://peco-uk.com/products/sl8351-peco-streamline-ho-turnout-c83-5-rh-ins) · [SL-8352 specification](https://peco-uk.com/products/sl8352-peco-streamline-ho-turnout-c83-5-lh-ins)

To reproduce the calibration, convert page 1 to SVG with `pdftocairo -svg`. Use PDF points from the top-left corner. Measure between through rail ends and average the centers of the two rail caps at the diverging end. Scale each hand to the printed through dimension. As a separate scale check, the 250 mm ruler spans 708.898 points. Using the ruler instead gives a through length of about 209.25 mm. This 0.55 mm difference is the observed scale discrepancy in the artwork.

| Template landmark (PDF points) | Left drawing, SL-8352 | Right drawing, SL-8351 |
| --- | --- | --- |
| Throat center | (171.671, 756.887) | (367.688, 757.656) |
| Through center | (171.671, 163.574) | (367.688, 164.266) |
| Centers of branch rail caps | (75.730, 167.814), (123.670, 157.850) | (415.688, 158.541), (463.629, 168.508) |
| Calibrated mm per PDF point | 0.353608 | 0.353561 |

At successive forward stations, take the midpoint between the gauge faces of the running rails. The throat gauge measured 16.51–16.55 mm. Interpolate across the 0.5 mm blade joint near station 94.6. Through the frog gap at stations 160–176.3, use the continuous stock rail and offset its gauge face by half the 16.5 mm gauge along the normal. Both rail caps and the two exit rail edges independently constrain the final tangent. Their slopes give 11.45°–11.50°.

The common entry straight ends near station 20. The final straight begins at (153, ±13.87) and runs 58.22 mm. The part table records the intervening centerline at 10 mm intervals. At forward stations 55, 75, 125 and 185 mm the absolute lateral offsets on the original traces are approximately 1.70, 3.24, 9.03 and 20.38 mm. Comparing the encoded line with each hand’s trace every 0.05 mm from stations 0.5 to 207.55 gives a maximum lateral difference of 0.142 mm at the switch toe and about 0.025 mm RMS. Both endpoints agree with their rail caps within 0.005 mm after calibration. These differences measure reproduction of the drawing. Physical fit was not measured. [Catalog stations for both hands](../catalog/parts/ho-peco-code83.toml)

## TOMIX 1261 and 1262

The individual product sheets identify the order of divergence. The first branch has R541 and the opposite branch has R280. The three switch settings are illustrated in the common manual, figure 5. In the yard drawing, figure 11, the blue through road measures 139.9 mm against the adjoining S140. Adding a C541-15 countercurve to either branch brings the exit parallel on a nominal 280 mm run at 37 mm track spacing. These are assembled dimensions. [TOMIX 1261](https://www.tomytec.co.jp/tomix/products/n/1261.html) · [TOMIX 1262](https://www.tomytec.co.jp/tomix/products/n/1262.html) · [Switch settings](https://www.tomytec.co.jp/support/manual/items/4543736012610_Manual_20251126.pdf#page=2) · [Yard assembly, figure 11](https://www.tomytec.co.jp/support/manual/items/4543736012610_Manual_20251126.pdf#page=4)

A full 15° R541 sector ends at (140.021, ±18.434). To give the R280 road the reflected endpoint and a 15° exit tangent, the equivalent circular construction needs equal entry and exit straights of (541 − 280) × tan(7.5°), or 34.36 mm each. Adding the countercurve gives (280.04, ±36.87). The 34.36 mm lengths describe the planning construction. Figure 1 depicts roughly 28 mm of straight stock rail at the entry and 29 mm at the exit, connected by a smoothly varying curve. The product sheets do not dimension the blade positions. [Detailed parts drawing, figure 1](https://www.tomytec.co.jp/support/manual/items/4543736012610_Manual_20251126.pdf#page=1)

Two independent vector checks constrain the approximation.

- **Detailed drawing.** On figure 1 (1262), use the straight rail-end planes at x = 65.477 and 277.918 PDF points, with throat center (65.477, 435.248), to scale the 140 mm body. Exclude joiners. Follow the midpoint of the intact R280 stock-rail outlines and offset it 7.338 points toward the route center along its normal. The paired rail ends put the R280 exit 140.038 mm forward and 18.535 mm right. At forward stations 45, 75 and 105 mm the traced offsets are 0.329, 2.983 and 9.176 mm. The planning profile gives 0.202, 2.965 and 9.057 mm. On the sampled curves the largest lateral differences were 0.131 mm for R280 and 0.152 mm for R541. The two diverging end faces independently give 15.00°. [Manual, figure 1](https://www.tomytec.co.jp/support/manual/items/4543736012610_Manual_20251126.pdf#page=1)
- **Both hands.** On page 2 of the rail standards, average the paired running-rail vectors for each labeled article. Rotate into the through frame and calibrate the 54.765-point through span to 140 mm. For 1261 the R541 and R280 exits measure (140.026, −18.556) and (140.019, +18.259). For 1262 they measure (140.019, +18.559) and (140.021, −18.248). All four lateral offsets agree with the nominal construction within 0.19 mm. [TOMIX rail standards, p. 2](https://www.tomytec.co.jp/tomix/nyumon/tomixrail/img/tomixrail_standard.pdf#page=2)

## Source fingerprints

| Reviewed PDF | SHA-256 |
| --- | --- |
| PECO SL-8351/8352 plan sheet | `31bc5277467d5f46078c7175a5d01abc31ac69692676bbe04a2fbbf1731914b7` |
| TOMIX 1261/1262 common manual | `038c71629a086552afba5e78fa2f628b030ee5f4f496d43eef7d16c2632ee5ef` |
| TOMIX rail standards | `a783936029d78c7134fba76d10021552b2e7e7d8a07135c0048cc7913ed86e9e` |
