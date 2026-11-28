# Lead and exit measurements for 118 PikePlanner turnouts

This review follows the 118 article IDs classified as **turnout leads and exits** in `sectional-9`. The separate article-identification review subsequently moved 24 more records into that category. Their measurements are recorded in the [24-article follow-up](pikeplanner-article-leads.md). All dimensions below describe nominal planning centerlines with the common throat at the origin and positive forward distance along its tangent. Drawing residuals describe agreement with the source artwork. Physical fit and production tolerances were not tested. [Article ledger](evidence/pikeplanner-catalog.csv) · [Phase 6](../ROADMAP.md#phase-6-offline-reference-collections)

## Results by manufacturer

The review added **88 definitions** to `sectional-11` and left **30 articles** deferred. That revision held 886 definitions across 42 system records. The Atlas Z No. 6 pair starts the Z-scale catalog. Its 10 mm drawing width is schematic. [Atlas Z parts](../catalog/parts/z-atlas-code55.toml) · [Atlas running gauge](https://shop.atlasrr.com/t-allscaletrack.aspx)

| Review group | Reviewed | Added | Deferred | Measurement record |
| --- | ---: | ---: | ---: | --- |
| Atlas N, HO and Z | 51 | 40 | 11 | [Calibrated bodies, frogs and branch exits](pikeplanner-leads-atlas.md) |
| O and S, including Atlas, Lionel and M.T.H. | 36 | 34 | 2 | [Rail-center profiles and crossover checks](pikeplanner-leads-os.md) |
| Bachmann, Life-Like, Kato and Fleischmann N/HO | 22 | 6 | 16 | [Siding dimensions, separate fitters and photo limitations](pikeplanner-leads-n-ho.md) |
| LGB G | 6 | 6 | 0 | [R3 and R5 planning profiles](#lgb-r3-and-r5) |
| Hornby OO | 3 | 2 | 1 | [Express and wye drawing measurements](#hornby-oo) |

The 30 holds consist of 11 Atlas wyes, curved turnouts and Super-Switch articles, 14 Bachmann E-Z Track turnouts, two Life-Like Code 100 turnouts, two Lionel O-height tubular switches and the Hornby wye. Six of the 24 reclassified articles also remain held, bringing the lead-and-exit queue to **36 turnouts**. The ledger names the specific source, disagreement or missing dimension for each article. [24-article follow-up](pikeplanner-article-leads.md) · [Current turnout backlog](pikeplanner-turnouts.md#remaining-work)

## LGB R3 and R5

LGB’s 2021 catalog pairs the R3 manual and electric versions on identical colored planning profiles. The R3 switch has a 440 mm through road. The R5 has a 600 mm through road and comes with a separate 150 mm straight. All six bodies have two reversible routes from the throat. [Track profiles, printed p. 121](https://champex-linden.de/cl_downloads/download_fremddokumente_2021/2021_lgb_katalog_en.pdf#page=123) · [Individual article specifications, printed p. 129](https://champex-linden.de/cl_downloads/download_fremddokumente_2021/2021_lgb_katalog_en.pdf#page=131)

| Right / left article | Branch from throat | Nominal exit forward | Nominal exit to the side | Drawing check (forward, lateral) |
| --- | --- | ---: | ---: | --- |
| 16040 / 16140 manual and 16050 / 16150 electric | R1195 × 22.5° | 457.31 mm | 90.96 mm | approximately (453.0, 89.9) mm |
| 18050 / 18150 manual | R2320 × 15° | 600.46 mm | 79.05 mm | approximately (600.0, 79.0) mm |

To reproduce the check, convert PDF page 123 to SVG with `pdftocairo`. Take the midpoints of the **colored planning band** at each end, excluding the rail joiners and drive. For the right R3, the through profile runs from x = 245.543 to 341.656 PDF points at y = 287.059. The branch ends near (344.50, 306.70). For the right R5 the corresponding values are x = 246.363 to 375.492, y = 374.619 and a branch end near (375.49, 391.61). Scale each by its own through length. Both hands show the curve band leaving the throat and turning through the last joint. The catalog uses full nominal sectors with zero added entry and exit straights. The R3 diagram's forward dimension differs from the nominal sector by about 1%.

## Hornby OO

**R8077 and R8078 express points.** Hornby specifies a 245 mm through road, nominal R852 and an 11.25° exit. Its planning drawing shows the rail ends and a varying branch curvature followed by a straight. Using only a circular R852 sector would place the branch exit at (166.22, 16.37) mm. QTrack uses the measured centerline of each hand, with the left and right lateral coordinates mirrored. [Hornby track geometry sheet](https://support.hornby.com/hc/en-gb/article_attachments/10406061442332) · [R8077](https://uk.hornby.com/products/left-hand-express-point-r8077) · [R8078](https://uk.hornby.com/products/right-hand-express-point-r8078)

On the single-page PDF, convert the rail strokes to SVG and average the coordinates of the corresponding cubic control points on the two running rails. In the untransformed SVG path coordinates, the through end centers have x = 604.822 and 736.206. The through length gives 1.86477 mm per coordinate unit. The diverging rail strokes begin at station 53.5 mm. They meet the final nearly straight tangent near (149.25, ±13.82) and end at (244.80, ±32.79) mm. The terminal section runs about 97.42 mm at 11.23°. Against 1,001 samples per cubic span on each drawing, the implemented polyline differs laterally by at most 0.19 mm, including the small offset at the drawn blade. This is a trace for layout planning. [Catalog stations](../catalog/parts/ho-hornby.toml)

**R8076 wye remains held.** The 2022 catalog labels the wye R8076 and shows two R628 countercurves. Hornby’s support sheet labels the corresponding diagram R632. Using the express point on the same sheet as the scale, those exit centers measure 169.1 mm forward and 14.4–14.6 mm to either side. The terminal rail slopes are about 9.6°, while the R628 nominal sweep is 11.25°. The product listing gives an overall 185 mm item length. These measurements do not fix the entry, terminal angle and rail ends of the exact R8076 together. Obtain a dimensioned R8076 rail-end plan or a calibrated overhead survey. [2022 geometry chart, printed p. 302](https://d63oxfkn1m8sf.cloudfront.net/6716/4328/0364/INT_Hornby_catalogue2022.pdf#page=151) · [Hornby support sheet](https://support.hornby.com/hc/en-gb/article_attachments/10406061442332) · [R8076 product and assembly description](https://uk.hornby.com/products/y-point-r8076)
