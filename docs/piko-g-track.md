# PIKO G-Track

Select **Scale → G** in the offline catalog. The 27 PIKO sections are grouped under straights, curves, turnouts, crossings and accessory tracks. Search by product number, radius family, or straight designation such as `G320`. The dimensions column shows the modeled rail length or centerline radius in the selected unit. Browser icons and layout rails use the same geometry. [Catalog definitions](../trackplanner/catalog.json) · [Unit formatting](../trackplanner/units.py)

![Installed catalog showing the mirrored left and right R1, R3 and R7 turnout diagrams with lengths, branch radii, angles and PIKO product numbers](images/piko-turnouts.png)

## Sectional dimensions

Dimensions below are in millimeters. Straight lengths use the detailed dimensional table on page 8 of the manufacturer’s brochure. For example, the G320 and G280 sections close a 600 mm module exactly. The newer 35207 uses the manufacturer’s published 920 mm product length. [PIKO G-Track brochure, pp. 4, 8–10, 14](https://www.piko-shop.de/en/medien/piko-g-tracks-brochure%2C-free-download-3193/vw_name-download.html) · [PIKO 35200](https://www.piko-shop.de/de/artikel/g-gerade-g-g320-4436.html) · [PIKO America 35207](https://www.piko-america.com/products/35207-box-of-12-g920-straight-track-36-2-g-scale)

| Type | PIKO product number | Modeled dimensions |
| --- | --- | --- |
| Straight | 35200 / 35201 | G320 = 321.54, G280 = 278.46 |
| Straight | 35202 / 35203 / 35204 | G160 = 160.77, G140 = 139.23, G95 = 96.15 |
| Straight | 35207 / 35208 / 35209 | 920 / 600 / 1200 |
| R1 curve | 35211 | R 600, 30° |
| R3 curve | 35213 / 35214 | R 921.54, 30° / 7.5° |
| R5 curve | 35215 / 35216 | R 1243.08, 15° / 7.5° |
| R7 curve | 35217 / 35218 | R 1564.62, 15° / 7.5° |
| R1 turnout, left / right | 35220 / 35221 | G320 through route, R 600 branch, 30° |
| R3 turnout, left / right | 35228 / 35229 | G280 + G140 = 417.69 through route, R 921.54 branch, 22.5° |
| R5 turnout, left / right | 35222 / 35223 | G320 + G160 = 482.31 through route, R 1243.08 branch, 22.5° |
| Curved turnout, left / right | 35224 / 35225 | Outer R 1243.08 through 37.5°, inner R 921.54 through 52.5° |
| R7 turnout, left / right | 35226 / 35227 | 600 through route, R 1564.62 branch, 22.5° |
| 30° diamond crossing | 35240 | Two G320 through routes intersect at their midpoints |
| Rerailer / road grade crossing | 35281 | One G320 through route with a deck approximately 155 wide |

The detailed R7 family radius on brochure page 4 carries one more decimal place than the product summaries on page 8. Turnout through lengths follow the section equivalences on page 9. Loose 7.5° curves supplied in switch boxes are separate pieces. The 35240 has four rail ends. The road on 35281 has no rail connectors. Page 14 identifies its included section as 35200. [PIKO dimensional brochure](https://www.piko-shop.de/en/medien/piko-g-tracks-brochure%2C-free-download-3193/vw_name-download.html) · [PIKO crossing specification](https://www.piko-america.com/products/30-crossing-track-g-scale)

## Geometry and connectors

The native ID is `g-piko.<product number>`. The connector order is part of the native saved-plan format. Straights and the rerailer use index 0 at positive x and 1 at negative x. Curves use index 0 at the lower end of the local chord and 1 at the upper end. On a turnout, index 0 is the shared throat, 1 is the through exit and 2 is the branch exit. For the two curved turnouts, 1 is the outside exit and 2 the inside exit. Facing along positive x, a left turnout branches toward positive y. On the diamond, 0–1 form the horizontal route and 2–3 form the route at +30°. The intersection has no connector. [Geometry construction](../trackplanner/catalog.py) · [Independent expected dimensions and order](../tests/test_piko.py)

A free end in the G-scale, 2-rail DC planning circuit accepts 27 PIKO and 22 LGB brass sections on the shared 45 mm Code 332 slip-joiner interface. An occupied connector offers none. Radius names are specific to each manufacturer. The LGB R3 curve and PIKO R5 curve have different centerlines. [PIKO cross-brand guidance and examples, pp. 11, 15](https://www.piko-shop.de/en/medien/piko-g-tracks-brochure%2C-free-download-3193/vw_name-download.html) · [LGB inventory and comparison](sectional-track-crosscheck.md)

Icons are original plan drawings from the centerlines and tangents. The standard 90 mm bed band is schematic. The rerailer uses the published approximate overall width. Neither is a surveyed clearance envelope. Individual sleepers, switch blades, motors, railhead profiles and crossing signs are outside the drawing. Physical fit and hosted round-trip support for these native IDs remain unverified.

## R5 evidence across production years

| Edition or sample | Evidence for modeling the five sections |
| --- | --- |
| 2011 announcement and December delivery | The announcement depicts a 30° R3 inside route and a G320 lead with two R3 arcs outside. A reviewer with a first delivered example reported a 52.5° inside route at about 920 mm and a 37.5° outside route at about 1240 mm. Two loose 7.5° extensions complete the combined geometry. [PIKO announcement](https://champex-linden.de/cl_downloads/download_fremddokumente_2011/2011_piko_neuheiten.pdf) · [December 2011 sample](https://www.spur-g-blog.de/2011/12/test-die-bogenweiche-von-piko/) |
| 2013 | PIKO specifies **1243.08 mm** for the 35216 centerline and **1243 mm** for the curved turnout's outer route. The dimensional comparison drawing shows the R5 turnout, short and full curves about one center. [PIKO catalog, PDF pages 52 and 55](https://champex-linden.de/cl_downloads/download_fremddokumente_2013/2013_piko_katalog_g.pdf) |
| 2014–2019 | The 2014 catalog already prints 1200 mm for the curved turnout. The 2015 leaflet and 2019 catalog also print 1200 mm for the short curve. This dates the change in the printed specification. [2014 catalog](https://champex-linden.de/cl_downloads/download_fremddokumente_2014/2014_piko_katalog_g.pdf) · [2015 leaflet](https://champex-linden.de/cl_downloads/download_fremddokumente/piko_gleis-flyer_stand_2015.pdf) · [2019 catalog, pp. 26–27, 33](https://www.piko.de/KAT_PDF/2019/99709.pdf) |
| 2022 and 2026/27 | In the brochure, p. 4 gives the R5 family radius to two decimal places. The dimensioned diagram on p. 15 puts 35223, 35216 and 35215 on the same 1243 mm circle. The 2026/27 US catalog repeats the drawing on p. 33 while the product descriptions on pp. 25–28 retain the 1200 mm value. PIKO America gives 1240 mm for the curved turnout. [PIKO engineering diagram](https://www.piko-shop.de/en/medien/piko-g-tracks-brochure%2C-free-download-3193/vw_name-download.html) · [US catalogs](https://www.piko-america.com/pages/catalogs) · [35224 product page](https://www.piko-america.com/products/manual-curved-switch-left-r3-r5-track-g-scale) |

The catalog uses the documented **1243.08 mm nominal R5** and **921.54 mm nominal R3**. Each route also matches the independent XTrackCAD 5.3.1GA drawing within 0.000001 in in the frame below. Coordinates are inches from the throat, with +x along the incoming travel direction. The right-hand drawing mirrors the lateral coordinate of the left-hand drawing. Index 0 is the throat for this comparison. The native short curve is first rotated into this frame. [XTrackCAD parameter package](https://archive.ubuntu.com/ubuntu/pool/universe/x/xtrkcad/xtrkcad-common_5.3.1GA-1_all.deb) · [Coordinate regression](../tests/test_piko.py)

| Part | Exit 1 (x, y) | Exit 2 (x, y) |
| --- | --- | --- |
| 35216 | 6.387972, −0.418690 | — |
| 35222 / 35223 | 18.988583, 0 | 18.728587, ±3.725348 |
| 35224 / 35225 | 29.792880, ±10.113320 | 28.783734, ±14.194567 |

As a separate shape check, the inner-to-outer chord ratios read from the two brochure photographs on p. 10 are about 1.014 and 1.017. For circular arcs with the catalog sweeps the predicted ratios are 1.020 at R1243.08 and 1.057 at R1200. Rail sleeves and perspective limit this comparison. No dimensioned factory revision notice or endpoint survey from separately dated production lots was found. The evidence establishes a nominal planning geometry and a change from the announced 2011 design. A physical tooling change between 2013 and 2014 remains unverified. The US 2026/27 PDF SHA-256 is `71d428786d1d0be4dd1b4eddf852916ffb2e73204af60421b66581decc8d2242`. The XTrackCAD G-Piko parameter file SHA-256 is `6fb49570f7d72b9dff8c9f4e08eaf4eaae679f82f5c1c61d118e6d276d6c72fc`.

## Research gaps

- **Accessories and flex track.** The 35280 bumper fits existing track. The 35270 clamp, 35271 drive and 35290/35292 joiners have no independent rail route. The 35282 powered rerailer is a loading aid. Flex rails and tie strips acquire their geometry during assembly. These items have no selectable fixed sectional endpoints. [PIKO brochure, pp. 10–12](https://www.piko-shop.de/en/medien/piko-g-tracks-brochure%2C-free-download-3193/vw_name-download.html) · [PIKO America powered rerailer](https://www.piko-america.com/products/35282-easy-railer-powered-rerailer-g-scale)

## Verification

The reference brochure PDF has SHA-256 `9c196be9045ff769eba982237eb7fe78ef9027e8c3c815625f0bf381c28da154`. The repository contains the independent numeric definitions and drawings. Catalog revision `sectional-5` includes 88 circuit-specific definitions. [Current cross-system tests and desktop evidence](sectional-track-crosscheck.md#verification) Its manifest records the source and SQLite SHA-256 digests. [Catalog manifest](../trackplanner/catalog-manifest.json)

The 0.6.0 package upgraded a disposable 0.5.0 installation on Ubuntu 26.04.1 LTS, GNOME 50.1, Qt/PySide6 6.12.0, Wayland, DP-1 at 133⅓%. The editor reopened the earlier N layout, showed the G families, saved a right R3 turnout with a 7.5° curve attached to its branch, and hid candidates at the occupied connector. A second installed process reopened the saved joint using JSON. Both launches reported zero endpoint gap, IP socket attempts, listeners and browser-engine detections. Unix-domain peers were Wayland, D-Bus and AT-SPI. Each trace covered 28 tasks. [Desktop measurements and trace hashes](evidence/piko-catalog.json) · [Installed test driver](../tools/gnome/exercise_catalog.py)

Run the following from the repository root with the local 0.5.0 and 0.6.0 bundles in `dist/`. The GNOME check uses a fresh data directory. Its user service allows AF_UNIX and AF_NETLINK, blocks IPv4 and IPv6, and traces each process and its descendants with `strace -f -yy`. [Restriction and launch commands](../tools/gnome/verify_installed.sh) · [Trace audit](../tools/gnome/audit_trace.py)

```sh
.venv/bin/python -m trackplanner.catalog_db validate
QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests -q
TRACKPLANNER_CATALOG=file QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests -q
bash tools/gnome/verify_installed.sh piko
```
