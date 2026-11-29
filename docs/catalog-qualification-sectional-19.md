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
