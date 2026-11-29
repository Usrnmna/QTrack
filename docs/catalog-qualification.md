# Sectional-18 catalog qualification

The source review started with 471 held rows in a 1,355-row ledger. Nineteen rows now map to 19 new planning definitions. Sectional-18 had 955 definitions in 44 systems. The 936 pre-existing definitions have identical geometry, ordered connectors, mating profiles and directed route samples under both runtime backends. [Article ledger](evidence/catalog-article-ledger.csv) · [Independent checks](../tests/test_catalog_qualification.py)

The subsequent review covers the 452 holds carried forward here. [Sectional-19 decisions and counts](catalog-qualification-sectional-19.md)

## Atlas N Code 55 reverse curves

Atlas lists 2030 at 30.609 inches for the No. 5 turnout and 2031 at 71 inches for the No. 7. The printed page identifies both articles but gives no sector. In the Atlas Track Planning Software 1.9.10 demo, select the Atlas-N-55 library and hover over the 30.61-inch and 71-inch pieces. The numbered tooltips report 30.79 inches / 11.25° for 2030 and 70.67 inches / 8.13° for 2031. These are circular sections with radial mating planes. QTrack uses the product catalog's nominal radii and the digital library's sectors. These are planning dimensions. The software and product radii differ by +4.5974 and −8.382 mm respectively. That difference alone changes the modeled arc length by about 0.90 and 1.19 mm. The angular readouts resolve 0.01°. They do not establish a manufacturing tolerance. The digital values require no scaling from a photograph. [Atlas catalog, PDF p. 41](https://download.atlasrr.com/AtlasTrackCatalog2024.pdf#page=41) · [Atlas planning software](https://shop.atlasrr.com/t-software.aspx)

Both curves have 9 mm gauge and the existing Atlas N Code 55 two-rail interface. With the local origin at mid-arc and the circle center at (+R, 0), end 0 is below the X axis and end 1 above it. The 0 → 1 route turns clockwise by the numbered sector. The outward headings are 275.625° / 84.375° for 2030 and 274.065° / 85.935° for 2031. The single route also traverses in reverse. [Part records](../catalog/parts/n-atlas-code55.toml)

### No. 5 branch fixture

Place left turnout 2050. Drag end 0 of 2030 onto the diverging end 2, then drag end 0 of the six-inch 2002 straight onto curve end 1. The 2050 through exit stays open. In **View → Measure track**, start on 2050 from 0 to 2. Continue on 2030 and 2002 from 0 to 1. One Undo after the last drop removes the straight and its joint. Redo restores the three-piece branch. [Native fixture](../tests/fixtures/atlas-no5-reverse-curve.trackplan) · [Desktop control test](../tests/test_magnetic_workshop.py)

The throat is (0, 0), +X follows the through road and +Y is to its left. The existing turnout trace ends at (152.4, 15.88) mm. Its final segment from (110, 7.31782) gives a heading of 11.416672481°. Subtracting the 11.25° curve leaves +0.166672481°. For entry and exit angles b and h, the curve advances R(sin b − sin h) along X and R(cos h − cos b) along Y. Project the 152.4 mm straight along h. The route length sums the turnout’s measured polyline, the circular arc and the straight. The numerical checks allow 0.000001 mm for the nominal plan and 0.000000001° for heading. [Turnout measurement and source uncertainty](turnout-leads-atlas.md#numbered-and-standard-turnouts)

| Measurement from the through axis | Expected | Wayland result after both reopens |
| --- | ---: | ---: |
| 2050[2] to 2030[0], mm | (152.400000, +15.880000) | (152.400000, +15.880000) |
| 2030[1] to 2002[0], mm | (304.032501, +31.260002) | (304.032501, +31.260002) |
| Far end of 2002, mm | (456.431856, +31.703331) | (456.431856, +31.703331) |
| Outward heading at far end | +0.166672481° | +0.166672481° |
| 2030 arc length | 152.655603 mm | 152.655603 mm |
| Along branch / straight-line | 458.830110 / 457.5316 mm | 458.8301 / 457.5316 mm displayed |

The outward headings at the first joint are +11.416672481° and +191.416672481°. At the second joint they are +0.166672481° and +180.166672481°. The signed lateral offset therefore increases slightly along the straight.

## Fixed track

| Series and article | Installed planning geometry | Evidence |
| --- | --- | --- |
| Atlas N Code 55 2070 and N Code 80 2570 | Single-track through truss, 254 mm | [Truss dimensions, track and both clearance profiles](https://shop.atlasrr.com/p-1295-nc55-through-truss-bridge-kit-black.aspx) · [Numbered variants, PDF p. 58](https://download.atlasrr.com/AtlasTrackCatalog2024.pdf#page=58) |
| Atlas N Code 55 2080 | Single-track through girder, 152.4 mm | [Numbered single-track kit](https://shop.atlasrr.com/p-1297-nc55-sgl-track-through-girder-bridge-kit.aspx) |
| Atlas HO Code 83 0592 / 0593 and Code 100 0885 / 0888 | Plate girder, 228.6 mm. Through truss, 457.2 mm | [Numbered bridge drawings, PDF p. 100](https://download.atlasrr.com/AtlasTrackCatalog2024.pdf#page=100) · [18-inch bridge with included track](https://shop.atlasrr.com/p-105-ho-code-83-through-truss-bridge-black.aspx) |
| American Flyer S FasTrack 6-47986 / 6-47987 / 6-47988 | 4½, 1¾ and 1⅜ inch straights | [4½-inch article](https://www.lionelstore.com/AF-4-1-2-Straight-FasTrack-6-47986) · [1¾-inch article](https://www.lionelstore.com/AF-1-3-4-Straight-FasTrack-6-47987) · [1⅜-inch article](https://www.lionelstore.com/AF-1-3-8-Straight-FasTrack-6-47988) |
| Fleischmann N 22238 | R1 feeder curve, 194.6 mm through 30° | [Unballasted track, R1 chart and 22238 special track](https://www.fleischmann.de/uploads/Unternehmen/2/Relaunch_Website/Technik-Info_N-Gleis_ohne_Schotterbett.pdf) |

A bridge track represents its installed single rail path with the system drawing width. Clearance, girders and piers require separate layout structures. Each straight uses the existing ordered ends at +X and −X.

## PECO Code 83 crossing and turnouts

SL-8364 has two independent roads, 0–1 and 2–3. Convert the numbered Insulfrog PDF to SVG with pdftocairo. Average the two rail-cap centers at each mating plane. In the SVG coordinate frame the centers on one diagonal lie near (232.85, 34.04) and (304.92, 902.68). The other diagonal reflects across the vertical center. Calibrate the 873-unit dimension to the printed 306.1 mm overall extent. The center-to-center diagonal measures 305.62 mm, bisected at 152.81 mm, with 9.49° between roads. The coordinate and angle checks allow 0.05 mm and 0.02° respectively for reading the drawing. [SL-8364 plan sheet](https://peco-uk.com/products/sl-8364-plan-sheet)

SL-8361 and SL-8362 share a 233.5 mm through length. In the left-hand drawing the white rail tops at the throat have centers near (170.055, 745.156) and (218.938, 745.355). The through ends are at y ≈ 85.68. Calibrate this span to 233.5 mm, or 0.354013 mm per drawing unit. The branch cap centers near (98.605, 90.252) and (146.838, 82.100) put the branch exit at (233.323, +25.409) mm. The opposite hand has the reflected profile. Along the blade and frog, trace the continuous outside stock rail and offset its center inward by half the throat rail-center spacing along the local normal. The traced branch reaches 3.363 mm lateral at 75 mm and 12.466 mm at 155 mm. Both hands use throat index 0, through index 1 and branch index 2. The through road measures 233.5 mm and the branch about 235.03 mm. The tests allow 0.05 mm on the digital endpoints and route lengths and 0.1° on the branch heading. [SL-8361/8362 sheet](https://peco-uk.com/products/sl-8361-sl-8362-plan-sheet)

## Indexed transitions

All three use the established straight frame. End 0 at +X belongs to the home series and end 1 at −X mates with the specified receiving series. The desktop fixtures join one ordinary straight at each side. The focused tests also try both straight ends on the wrong side of each adapter.

| Article | Pitch | End 0 / end 1 |
| --- | ---: | --- |
| Minitrix 14590 | 104.2 mm | Code 60 / earlier 149xx Code 80. [Trix article](https://www.trix.de/en/products/details/article/14590) |
| PIKO 55208 | 61.88 mm | A-Track / Fleischmann PROFI. This qualifies one of the receiving series named by PIKO. Article 55207 goes to the older hollow-profile track, a different interface. [55208 specification](https://www.piko-shop.de/en/artikel/adapt.trackcode-10062-mm%2C2-pcs-616.html) · [55207 specification](https://www.piko-shop.de/en/artikel/adapt.trackold-piko62-mm%2C2-pcs-615.html) |
| Roco 61120 | 100 mm | geoLINE / ROCO LINE, 2.1 mm rail, two-rail DC. [Roco article](https://www.roco.cc/rde/produkte/gleise/h0-geoline/sonstiges/61120-ubergangsgleis-g100.html) |

## Source-record reconciliation

| Starting primary group | Starting rows | Newly qualified | Still held from this group |
| --- | ---: | ---: | ---: |
| Fixed sections | 145 | 14 | 131 |
| Turnouts and compound routes | 203 | 2 | 201 |
| Interfaces and other geometry | 123 | 3 | 120 |
| Total | 471 | 19 | 452 |

Two retained articles changed primary group in the ledger. Atlas 2095 needs positive article identification. The numbered Atlas crossing page lists 2040–2045. TOMIX 1633 is the indexed AT212-15 turntable and now appears under moving interfaces. The original source IDs and upstream verification flags remain intact. [Atlas crossings](https://shop.atlasrr.com/c-719-n-scale-code-55-crossings.aspx) · [TOMIX 1633](https://www.tomytec.co.jp/tomix/products/n/1633.html)

The starting rows cite 160 distinct source URLs after removing page fragments. Ten references covering 37 retained rows could not be reopened from the host. The ledger flags HTTP, certificate or timeout failures on those rows and preserves the previous findings.

The ledger records the available reference and outstanding measurement or representation for each retained source ID. A page locator can identify lettering without establishing a usable dimension. Several PECO sheets still need calibrated centerlines and terminal tangents. The two Lionel 1122 source IDs still need production-tooling identification. Parallel slabs need independent occupied tracks in a single body, center studs need pickup and return contacts, and a turntable needs position-dependent connections. [Article ledger](evidence/catalog-article-ledger.csv) · [Turnout measurement method](turnout-drawing-review.md#completing-a-turnout-record)
