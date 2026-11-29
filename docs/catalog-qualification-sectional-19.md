# Sectional-19 catalog qualification

The review began at `96ede65` with 955 definitions, 44 systems and 452 held source IDs. Of these IDs, 26 now identify new fixed sections, six identify retail sets or accessories with no independent fixed section, and 420 remain held. No source ID gained a mapping to a previously qualified section. One additional definition represents the green Kato span supplied in set 20-823. The resulting catalog has **982 definitions in 44 systems**. All 903 ledger rows outside the starting cohort retain their earlier fields. [Article ledger](evidence/catalog-article-ledger.csv) · [Previous qualification](catalog-qualification.md)

## PECO turnout measurements

The two Insulfrog No. 8 drawings were measured independently. Convert the manufacturer's one-page PDF to SVG with pdftocairo. At each end, average the midpoints of the two bare rail faces. In drawing coordinates the right and left throat centers are respectively (335.1914, 942.9297) and (196.5527, 943.1797). The dimension between throat and through end gives 321.3 mm per 910.007813 drawing units, or 0.353074 mm/unit. Orient +X along the through road, with +Y to its left. Follow the uninterrupted outside stock rail through the blade and frog, offsetting from its outer face by the measured throat half-width along the local normal. This uses the same rail-end and stock-rail construction as the earlier No. 5 and No. 6 turnouts. [Numbered SL-8381/8382 sheet](https://peco-uk.com/products/sl-8381-sl-8382-plan-sheet) · [Earlier Code 83 trace](catalog-qualification.md#peco-code-83-crossing-and-turnouts)

| Bare turnout | Through end (mm) | Branch end (mm) | Outward branch heading | Along branch (mm) |
| --- | --- | --- | ---: | ---: |
| SL-8381 right | (321.3, 0) | (321.2931, −25.5751) | −7.17° | 322.5702 |
| SL-8382 left | (321.3, 0) | (321.2931, +25.5741) | +7.17° | 322.5702 |
| SL-E391F small right | (123, 0) | (121.866, −13.158) | −10° nominal | ≈122.87 |
| SL-E392F small left | (123, 0) | (121.848, +13.203) | +10° nominal | ≈122.87 |

For the No. 8, the shared entry runs to about 22.4 mm and the exit tangent starts at about 227 mm. At x = 75, 155 and 227 mm the branch offsets are about 1.912, 6.553 and 13.716 mm. Reflecting the two independent measurements gives about 0.001 mm disagreement at the exit. Regression allowances are 0.05 mm and 0.03° for the digital plan. The vector sheet used for measurement has SHA-256 `d24d5a4ac3ada0e04189f4224b7bf2afcd837e7aa08452c6aa68242419acd37b`. [Authored stations](../catalog/parts/ho-peco-code83.toml) · [Independent checks](../tests/test_catalog_qualification.py)

The Code 55 Electrofrog pair has a raster plan sheet. Calibrating each hand against its 123 mm through road gives 0.08477 and 0.08480 mm/pixel. Rail caps locate the exit. A stock-rail fit over the final straight gives absolute slopes of 9.47° and 9.73°. The planning trace uses the manufacturer's 10° exit, a shared lead to about 17 mm, and a final tangent from about 85 mm. Both rail-cap midpoints support the shared nominal endpoint (121.86, ±13.18) mm. Allow 0.35 mm and 0.6° at the mating planes and about 0.5 mm when reading internal stations. All four turnouts use throat 0, through exit 1 and branch exit 2. The two throat-to-exit routes are reversible. The exits have no route to one another. [Paired sheet](https://peco-uk.com/products/sl-e391f-sl-e392f-plan-sheet) · [Numbered product and nominal geometry](https://peco-uk.com/products/sle391f-peco-streamline-n-turnout-c55-sm-rad-rh-ele) · [Catalog stations](../catalog/parts/n-peco-code55.toml)

### Code 100 Insulfrog rail-end review

All six articles remain held. The numbered OO/HO sheets identify SL-91/95/88 as right-hand and SL-92/96/89 as left-hand. They share illustrations with the corresponding SL-E Electrofrog versions. PECO's 1994 catalog confirms the six unsuffixed Insulfrog numbers and hands. The current SL92 product title says right-hand, in conflict with both the catalog and the drawing. The sheets give no tooling revision or specimen identifiers. [Small sheet, p. 1](https://peco-uk.com/products/sl-91-sl-92-plan-sheet) · [Medium sheet, p. 1](https://peco-uk.com/products/sl-95-sl-96-plan-sheet) · [Large sheet, p. 1](https://peco-uk.com/products/sl-88-sl-89-plan-sheet) · [PECO catalog, printed p. 26](https://www.ness-st.co.uk/pdf/Peco%201994%20Catalogue.pdf) · [SL92 listing](https://peco-uk.com/products/sl92-peco-streamline-oo-ho-turnout-c100-sm-rad-rh-ins)

**Sheet measurements.** The throat midpoint is (0, 0), with +X toward the through exit and +Y to its left. Connector 0 faces 180° and connector 1 faces 0° in this reference frame. The through length is the printed calibration dimension. The branch columns are approximate readings from each labeled illustration. Physical endpoint positions, terminal headings and branch route lengths still need independent confirmation.

| Article | Hand | mm/pixel | Through (mm) | Branch face midpoint (X, Y mm) | Branch exit tangent | Along branch (mm) |
| --- | --- | ---: | ---: | --- | ---: | ---: |
| SL-91 | Right | 0.08478 | 185.5 | (182.8, −24.8) | −13.0° | 184.9 |
| SL-92 | Left | 0.08478 | 185.5 | (182.8, +24.8) | +13.0° | 184.9 |
| SL-95 | Right | 0.08470 | 219.5 | (216.7, −24.9) | −12.2° | 218.6 |
| SL-96 | Left | 0.08468 | 219.5 | (216.7, +24.9) | +12.2° | 218.6 |
| SL-88 | Right | 0.08474 | 259 | (256.1, −25.3) | −10.5° | 257.7 |
| SL-89 | Left | 0.08472 | 259 | (256.1, +25.3) | +10.5° | 257.7 |

The first review estimated (X, |Y|) at (182.87, 24.21) mm for small, (216.68–216.72, 24.60) mm for medium and (256.06, 25.18–25.27) mm for large. Those picks located contrasting pixels near the ends. The revised picks locate the running head within the visible face. This matters most on the small turnout, where it changes the transverse reading by about 0.6 mm.

**Rail-face picks.** Extract page 1 with `pdfimages -png`. Pixel coordinates below use the top-left of each embedded raster, with left-hand images flipped horizontally for reading. Each pair marks the centers of the running heads where the metal ends. Shadow edges and projections beyond the rail head are excluded. Average the two points at each end. Rotate onto the axis between the throat and through midpoints, scale by the printed length and restore the hand's sign.

| Article | PDF image index | Throat faces (px) | Through faces (px) | Branch faces (px) |
| --- | ---: | --- | --- | --- |
| SL-91 | 0 | (129,2222) (335,2222) | (125,33) (330,35) | (418,44) (622,86) |
| SL-92 | 1 | (129,2222) (335,2222) | (125,33) (330,35) | (418,44) (622,86) |
| SL-95 | 1 | (173,2608) (379,2611) | (162,18) (366,18) | (460,27) (656,73) |
| SL-96 | 0 | (173,2611) (379,2613) | (162,20) (366,20) | (460,28) (657,75) |
| SL-88 | 1 | (155,3106) (358,3107) | (149,50) (351,50) | (448,60) (649,107) |
| SL-89 | 0 | (157,3110) (360,3110) | (151,53) (354,53) | (451,63) (652,110) |

For the branch trace, follow the continuous outside rail head from the shared throat past the frog. At 5 mm X intervals, take the median lateral position within 2 mm of the station. Offset toward the centerline by half the throat rail-head spacing, accounting for local slope. Join these stations to the measured branch midpoint and sum the segment lengths. At X = 50, 100 and 150 mm the absolute offsets are approximately 2.3, 8.4 and 18.1 mm for the small size, 1.3, 5.3 and 12.0 mm for the medium, and 1.3, 4.7 and 9.4–9.5 mm for the large. Doubling the station interval changed the route estimates by at most 0.03 mm. This checks sampling only.

Fit each branch running head over the interval 4–20 mm back from its tip and evaluate the mean of the two fitted lines at the branch midpoint's X. The resulting absolute Y differs from the face pick by about 0.64 mm (small), 0.42–0.45 mm (medium) and less than 0.02 mm (large). Changing the fit interval to 2–12 or 5–28 mm gives absolute headings of 12.3–13.6°, 12.0–12.4° and 10.4–10.5°, respectively. The earlier stock-rail method gave about 13.7°, 13.0–13.1° and 12.2–12.3°. Three pixels alone span about 0.25 mm. In particular, the large pair's agreement in Y conceals a substantial disagreement in heading. These method differences preclude an article acceptance tolerance from the sheets alone.

**Independence of the evidence.** After reflection, sleeper grain and surface details coincide between the two hands on every sheet. For example, compare 375 × 120 px patches starting at x = 120 and y = 240, 1050 and 1930 in image 0 against image 1. Align by (0,0) px for small, (0,−2) for medium and (−3,−3) for large in the branch-right orientation. Pearson correlations after subtracting a 2 px Gaussian blur exceed 0.99 in all nine patches. The two labels support the intended hands, but contain effectively the same photographic evidence for each size.

Paul J. Dolkos's independent turnout survey gives straight-leg and straight-line diverging-leg measurements for three matching left-hand article numbers. The reported pairs in inches are 7 1/4 and 7 3/16 (SL-92), 8 5/8 and 8 1/2 (SL-96), and 10 3/16 and 10 1/16 (SL-89). The table identifies a 10° **frog** angle for each and marks the diverging rail as curved through the frog. It gives neither the branch's transverse rail-face coordinate nor its terminal tangent. Its diverging-leg dimension cannot certify an along-rail length. No corresponding right-hand samples are identified in the table. [“Will the turnouts fit?”, definitions on p. 54 and HO measurements on p. 57](https://www.trains.com/wp-content/uploads/2023/09/Model-Railroad-Planning-2007.pdf#page=57)

**Evidence needed for admission.** For each numbered Insulfrog article, obtain a dimensioned drawing or measurements of an identified, untrimmed specimen. Locate both rail faces at each end relative to the throat and record branch centerline stations through the curve and on the terminal tangent with their uncertainty. For the small and medium pairs, distinguish the two competing lateral positions at the branch face. For the large pair, distinguish an approximately 10.5° terminal tangent from the earlier approximately 12.3° fit. The six holds have no placeable IDs or native examples. A future joined check can use a straight road of the existing same-profile SL-93 or SL-94 diamond, or a straight flex section of the same system. [Current Code 100 catalog](../catalog/parts/ho-peco-streamline-100.toml) · [Article dispositions](evidence/catalog-article-ledger.csv)

## Fixed sections and interfaces

The catalog inherits gauge, circuit and mating profile from each existing system. Nominal straight length L puts connectors 0 and 1 at (+L/2, 0) and (−L/2, 0) with outward headings 0° and 180°. On a circular section of radius R and sweep A, both endpoints have x = R(1 − cos(A/2)), and y is −R sin(A/2) at 0 and +R sin(A/2) at 1. Outward headings are 270° + A/2 and 90° − A/2. Arc length is R times A in radians. Each section has one reversible rail path. The tests compare nominal positions and lengths to within 0.000001 mm. Trackbed outlines and structures are schematic. [Mating profiles and gauges](../catalog/systems.yaml) · [Article evidence and variant limits](evidence/catalog-article-ledger.csv)

| Family | Accepted planning dimensions |
| --- | --- |
| TOMIX N Fine Track wood-sleeper viaducts | 1071/1072/1075/1076 are respectively 140/280/99/158.5 mm. 1171/1173/1174 are R280/R243/R354 mm, each 45°. The seven successor listings in the ledger identify the discontinued articles individually. |
| PECO N Setrack ST-4, 1994 edition | R228 mm, 32 sections per circle, hence 11.25°. The current listing gives 34. The dated catalog ID identifies the earlier variant. [PECO 1994, PDF p. 14](https://www.ness-st.co.uk/pdf/Peco%201994%20Catalogue.pdf#page=14) |
| Kato N curved deck girders | Set 20-823 has four green 20-466 spans at R448 mm, 15° each. Set 20-824 has four previously cataloged red 20-470 spans at R481 mm, 15° each. Each set assembles to 60° with three internal joints. [Kato bridge families](https://www.katomodels.com/product/n/deck_gutter) · [Numbered parts list](https://www.katomodels.com/unitrackplan/common_parts_namelist.pdf) |
| Atlas N Code 65 True Track | G2498 has two left and two right 2 in straights with beveled roadbeds. The two placement IDs share retail number G2498 and 50.8 mm rail geometry. [Atlas G2498 specification](https://shop.atlasrr.com/p-65474-n-true-track-gray-ballast-2-beveled-track-sections-for-5-turnout-2-left-2-right.aspx) |
| Atlas HO through plate girders | Code 83 70000027/70000029 and Code 100 0880/0882 have 9 in rails (228.6 mm) over 8 in girders. Each numbered single-track or add-on kit supplies one span. The ledger links the four specifications. |
| S and O track | MTH S-Trax 35-1009 is R25 in (635 mm), 15°. American Flyer 6-49895 and 6-49085 are 5 and 10 in. Conventional O FasTrack 6-12060 and 6-81294 are 5 in. The block section assumes its jumpers fitted. These records cover the rail paths. [MTH half curve](https://www.mthtrains.com/products/35-1009) · [Lionel catalog](https://catalogs.lionel.com/19bb/offline/download.pdf#page=115) · [SensorTrack](https://control.lionel.com/docs/sensortrack/) |

Fleischmann N unballasted 22244 has two 104.2 mm through roads crossing at 30°. The numbered assembly drawing places the intersection at the center of each road. On the enlarged assembly illustration the axial span covers approximately x = 283–518 pixels, with center near 400. The diagonal end caps project to about 296 and 506. The schematic supports bisection to approximately 1 mm. HO PROFI 6162 and 6163 have a 200 mm main road and 210 mm diagonal at +18° and −18° respectively. The paired drawings place both rail-cap pairs symmetrically about the intersection. The axial projection of the diagonal is 199.72 mm against the 200 mm grid. Center the two nominal roads on their intersection, index each from its negative to its positive end, and allow only 0–1 and 2–3 in either direction. The N source prefix says “bedded” but the numbered 222xx parts belong to the unballasted family. [N drawings, PDF p. 42](https://www.bahnorama.ch/data/downloads/Fleischmann/archiv/Fleischmann_Zubeh%C3%B6rkatalog_2019.pdf#page=42) · [HO drawings, PDF p. 55](https://www.bahnorama.ch/data/downloads/Fleischmann/archiv/Fleischmann_Zubeh%C3%B6rkatalog_2019.pdf#page=55) · [PROFI grid](https://www.fleischmann.de/uploads/Unternehmen/2/Relaunch_Website/Technik-Info_Profigleis_H0.pdf)

## Source-record reconciliation

| Primary reason | Starting | Still held under this reason |
| --- | ---: | ---: |
| Crossing geometry | 51 | 48 |
| Curve geometry | 39 | 34 |
| Identity or length | 41 | 24 |
| Turnout leads and exits | 36 | 36 |
| Turnout template measurement | 61 | 57 |
| Turnout compound geometry | 23 | 23 |
| Turnout article or configuration | 2 | 2 |
| Parallel or compound routes | 78 | 77 |
| Stud-contact system | 44 | 44 |
| Terminating routes | 33 | 33 |
| Cant and transitions | 14 | 14 |
| Variable geometry | 10 | 10 |
| Interface or circuit | 9 | 11 |
| Pack or host track | 6 | 1 |
| Turntable interface | 5 | 6 |
| **Total** | **452** | **420** |

The 26 admissions comprise 14 identity/length rows, five curves, three crossings and four turnouts. The six non-sectional articles are Kato 20-421, 20-823 and 20-824, Hornby R645, LGB 10520 and PECO NB-56F. The PECO inspection pit takes user-cut rail. LGB 10151 remains held because its two 150 mm components have different circuitry. Hornby R070 moved to turntables. Lionel 6-37110 and American Flyer 6-49896 moved to interface/circuit because their DC input matters to compatibility. The four original identity fields were preserved for every row. [Article decisions and primary sources](evidence/catalog-article-ledger.csv)

The 452 rows referred to 157 distinct source URLs before follow-up. Shared sources were checked once. Of those original URLs, 29 were PDFs, 26 were PECO sheet listings with drawing text, 77 were other web pages, 15 were images or archives and 10 could not be reopened. A page-number text match establishes where to look for an article. Calibration, rail-path and compatibility evidence are separate requirements. The ledger retains prior measured findings where they still apply and names unresolved dimensions, production variants or interfaces. Where a source was unavailable, the lookup result identifies the need for a replacement drawing or measurement.

Two examples illustrate the remaining evidence work. The large PECO N turnout sheets place the branch at x ≈ 162.79 mm and |y| = 13.07–13.28 mm after calibration to the 164 mm through rail. Their 8.27–8.46° exit traces disagree with the 10° marking. For the PECO Code 100 small, medium and large pairs the raster cap and extrapolated stock-rail estimates differ by approximately 0.4–1.2 mm. Bare rail-end and tangent measurements would resolve these holds. For Fleischmann 22245 a pair of centered 112.6 mm diamonds at 15° would yield 29.14 mm transverse spacing, but the assembly diagram labels 33.6 mm. Establish both mating-plane lengths and the intersection position before defining that crossing. [Turnout sheets and per-hand measurements](evidence/catalog-article-ledger.csv)

Separate model decisions apply to center-stud contact and return paths, single-ended track with an internal buffer stop, flat-to-banked handed interfaces, numbered track with a saved adjustable length, parallel track on one base, and moving turntable approaches. A model decision also depends on evidence for the particular article. For example, a terminating section needs its attachable rail end and stop position, and a turntable needs its pivot, approach angles and permitted deck alignments. [Design constraints by family](manufacturer-track-review.md#remaining-work)

## Desktop exchange

A fresh profile on GNOME Wayland, DP-1 at 133⅓%, used the catalog list and default magnetic placement. Each final drop previewed its indexed joint. Undo removed the final piece and joint and Redo restored the layout. Each example was saved to the library with SQLite active. A fresh JSON-backed process reopened each library plan and saved its native copy. A third process opened each copy with SQLite active. The backend indicator and runtime selection agreed in every process. The checks compared the complete plan, including instance IDs, poses and joints, plus quantities, directed route samples and both Measure track distances. [Fourteen native fixtures](../tests/fixtures/sectional-19/) · [Article sequences, connector indices and expected lengths](../tests/test_catalog_joined_examples.py)

| Native example | Along track (mm) | Straight line (mm) |
| --- | ---: | ---: |
| peco-no8 | 645.1404 | 644.5269 |
| peco-small-code55 | 245.6459 | 245.09 |
| peco-1994-half-curve | 131.7677 | 131.5536 |
| tomix-wood-viaduct | 1366.294 | 982.2338 |
| kato-green-bridge | 469.1445 | 448 |
| kato-red-bridge | 503.702 | 481 |
| fleischmann-n-diamond | 208.4 | 208.4 |
| profi-diamonds | 410 | 410 |
| atlas-beveled-pair | 101.6 | 101.6 |
| atlas-bridge-code83 | 457.2 | 457.2 |
| atlas-bridge-code100 | 457.2 | 457.2 |
| mth-half-curve | 420.2426 | 418.9093 |
| af-accessories | 381 | 381 |
| lionel-accessories | 254 | 254 |

Both existing controls reopened in all three processes. The Atlas No. 5 branch measured 458.830110 mm along and 457.531573 mm direct. The 14-piece Hornby oval measured 2009.610477 mm around the circuit, with endpoint separation below 0.000001 mm. The digital checks establish planning geometry. Physical fit, the A4 print-and-measure check and installed candidate qualification remain separate. [Atlas branch](../tests/fixtures/atlas-no5-reverse-curve.trackplan) · [Hornby oval](../tests/fixtures/hornby-tt-oval.trackplan)
