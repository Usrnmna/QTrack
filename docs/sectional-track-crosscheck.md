# Sectional track and circuit compatibility

Revision `sectional-5` contains 88 planning definitions for 78 distinct catalog sections. Ten ordinary Lionel FasTrack sections have separate AC and DC identities. Select **Scale → Circuit → Track system**. A selected endpoint locks the scale and circuit, then filters by running gauge, rail count, joiner and occupancy. Placing independent lines on one board is supported. Moving a connected group follows its saved joints. [Catalog](../trackplanner/catalog.json) · [Connection rule](../trackplanner/catalog.py) · [Import validation](../trackplanner/importer.py)

## LGB and PIKO G

All 58 distinct entries on the four pages of LGB’s English Railtracks index were checked against the 2021 LGB catalog and PIKO’s track-system guidance. PIKO’s comparison sheet covers a subset of the LGB system. The audit scope is the listed brass garden track, associated fittings and sets. Discontinued regional assortments outside those sources remain unverified. [LGB Railtracks](https://www.lgb.com/products/accessories-track/railtracks) · [LGB catalog, pp. 121–134](https://champex-linden.de/cl_downloads/download_fremddokumente_2021/2021_lgb_katalog_en.pdf) · [PIKO G-Track, p. 15](https://www.piko-shop.de/en/medien/piko-g-tracks-brochure%2C-free-download-3193/vw_name-download.html)

| LGB product numbers | Disposition and dimensions |
| --- | --- |
| 10040, 10050, 10070, 10080, 10150, 10000, 10600, 10610 | Selectable straights, respectively 41, 52, 75, 82, 150, 300, 600 and 1200 mm. PIKO’s comparison uses the 150, 300, 600 and 1200 mm LGB sections. Two PIKO G320 + G280 sections together span 600 mm. |
| 11000, 11020, 11040 | R1 center radius 600 mm, respectively 30°, 15°, 7.5°. LGB 11000 and PIKO 35211 have matching nominal centerlines. |
| 15000, 16000 | R2 780 mm / 30° and R3 1195 mm / 22.5°. PIKO’s overlay rounds LGB R2 to 775 mm. The model follows LGB’s own dimensional table. PIKO R3 is 921.54 mm. |
| 18000, 18020 | R5 2320 mm / 15° and 7.5°. PIKO R5 is 1243.08 mm. |
| 10007, 10152, 10153, 10560, 11152 | Selectable road crossing (300 mm), separation, interrupter and uncoupler straights (150 mm), and R1 separation curve (600 mm / 15°). Icons show the rail paths. The separation/uncoupling hardware and circuit operation are outside the model. |
| 13000, 13200 | Selectable diamonds. The 30° piece has 341 and 300 mm routes. The 22.5° piece has two 375 mm routes. Each has four ends with the two through paths indexed 0–1 and 2–3. |
| 12000, 12050, 12100, 12150 | Selectable R1 manual/electric turnouts from the LGB planning equivalence to 10000 and 11000. [Turnout drawing review](turnout-drawing-review.md#qualified-turnouts) |
| 16040, 16050, 16140, 16150 | R3 manual/electric turnouts. The 440 mm through and full R1195 × 22.5° branch are selectable. [LGB profile measurements](turnout-lead-review.md#lgb-r3-and-r5) |
| 18050, 18150 | R5 turnouts with 600 mm through and an R2320 × 15° branch. The supplied 150 mm straight is separate. |
| 12360, 13100 | Staggered three-way and offset 90° crossing. [Qualified geometry and connector order](phase-6-catalog.md) |
| 12260 | The 375 mm through roads and R600 slip arcs need measured tangent transitions. [Remaining compound geometry](phase-6-catalog.md#retained-holds) |
| 10090, 10320 | The adjustable straight covers 88–120 mm. The old-style buffer stop terminates a route. Neither has the fixed two-ended through geometry of a standard straight. |
| 10003, 10005, 10210, 10220 | Flex components, rack and rack holders. Installed shape depends on assembly or supporting track. |
| 10001, 10260, 10310, 10316, 10520, 10710, 11500, 12010, 12040, 12060, 12070, 12140, 17050 | Joiners, bumpers, uncoupler, cable holders, clips, turnout fittings and magnet. These add to existing track. |
| 10151, 19901, 19902, 19904 | Reverse loop, siding, station and starter assortments. Count and place the individual sections. |

The hosted catalog’s 21 entries include 10040 and 10050 at 410 and 520 mm. The native 41 and 52 mm pieces have distinct IDs. Opening a plan containing either erroneous hosted ID reports a missing definition. The hosted library also retains a deprecated R3 turnout. The native catalog uses manufacturer product numbers for the qualified diamonds. LGB and PIKO can meet at the qualified 45 mm brass slip joint. Their different radii and sectional lengths remain visible after attachment. [LGB 10040](https://www.lgb.com/products/details/article/10040) · [LGB 10050](https://www.lgb.com/products/details/article/10050) · [PIKO production-year investigation](piko-g-track.md#r5-evidence-across-production-years)

## O gauge

The O number is a manufacturer's nominal curve designation. The radius below is measured from the circle center to the center rail. The sector angle determines how many sections close a circle. Both the O number and the center radius appear in the browser and quick menu in the selected units. All four O systems have separate joiner profiles. [Lionel catalog, FasTrack geometry](https://catalogs.lionel.com/13signature/offline/download.pdf) · [Lionel Collectors Club FasTrack reference](https://www.lionelcollectors.org/ask-our-expert/faq/-in-category/categories/faq/lionel-fastrack-layouts-and-operation)

| Series | O designation → modeled center radius in inches | Included sector angles in the same order |
| --- | --- | --- |
| Lionel FasTrack | O36 → 18, O48 → 24, O60 → 30, O72 → 36, O84 → 42 | 45° and 22.5° / 30° and 15° / 22.5° / 22.5° and 11.25° / 11.25° |
| M.T.H. RealTrax | O42 → 21, O54 → 27, O72 → 36 | 30° / 30° / 22.5° and 11.25° |
| M.T.H. ScaleTrax | O54 → 27, O72 → 36, O80 → 40 | 22.5° / 22.5° / 22.5° |
| Lionel tubular O | O31 → approximately 14.142 | 45°. The O31 outside footprint includes the ties. |

RealTrax 40-1054 needs twelve O54 sections per circle. ScaleTrax 45-1007 needs sixteen. M.T.H.’s RealTrax product pages contain conflicting generic captions. The per-part drawing for 40-1054 gives a 27 in center radius and a 30° sweep. RealTrax and ScaleTrax straight/turnout ranges, additional fractional curves and adapter interfaces have no qualification in this revision. O31 M.T.H. center radii and the center radius of later Lionel wide tubular track remain unverified. Lionel’s 1965 manual shows a 31 in standard circle and a 74 in wide-radius footprint. Tubular O31 uses the reported center-rail geometry as a planning approximation. [M.T.H. 40-1054](https://www.mthtrains.com/products/40-1054) · [M.T.H. 40-1049](https://www.mthtrains.com/products/40-1049) · [M.T.H. 45-1007](https://www.mthtrains.com/products/45-1007) · [M.T.H. 2014 catalog, p. 166](https://d2frr7198pxftr.cloudfront.net/production/public/2014_v_2.pdf) · [Lionel 1965 manual, p. 15](https://clintjefferies.com/traindocs/LionelOperatingandIntsructionManual_1965%28larger%29.pdf) · [Tubular center-rail measurements](https://www.ogrforum.com/topic/dimensions-of-a-circle-o31-track)

### Power and rail count

Conventional AC and DC describe the **planned supply**. Passive rail can be used with different supplies. For Lionel O FasTrack, the existing definition IDs represent the conventional 3-rail AC plan. Select **3-rail DC** for an independent DC-powered FasTrack line. Its ten passive straight and curve definitions carry separate native IDs through save, export and reopen. The terminal and uncoupler have only a qualified AC entry. A legacy export carries no measured supply voltage. Its original IDs keep the conventional planning profile. Lionel documents AC transformer and DC wall-pack operation. A turnout motor’s accessory supply is independent of the rails’ traction circuit. DCC, command-control electronics, isolation gaps and wiring are outside this circuit check. [Lionel transformer and DC wall-pack applications](https://control.lionel.com/docs/lionel-power-and-power-controllers/) · [Lionel DC track connection](https://myos.lionel.com/track) · [Circuit and route regression](../tests/test_sectional.py)

## Verification

The independent catalog checks cover all five PIKO route drawings, 22 LGB sections, every included O curve, like-for-like attachments and mismatched circuit attempts. The Qt tests exercise scale and circuit selectors, node filtering, full white workspace framing and the optional world-aligned grid. Installed acceptance runs the 0.6.0 → 0.7.0 upgrade in a temporary Ubuntu GNOME profile and reopens a PIKO 35224 to LGB 16000 joint from the second catalog backend. [Geometry and circuit tests](../tests/test_sectional.py) · [PIKO fixture coordinates](../tests/test_piko.py) · [Qt browser tests](../tests/test_catalog_browser.py) · [Installed desktop evidence](evidence/sectional-5.json)

The verified install used Ubuntu 26.04.1 LTS, GNOME Shell 50.1, Qt/PySide6 6.12.0, Wayland, DP-1 at 133⅓%. Both launches traced 28 tasks each with zero IP socket attempts, listeners or browser-engine detections. Wayland, D-Bus and AT-SPI used Unix-domain sockets. The saved joint connected LGB part 2 endpoint 1 to PIKO part 1 endpoint 2 with a gap of 0 m in both backends. The screenshot shows the white workspace extending beyond the board outline, with 100 mm grid spacing. Forty portable/Qt tests passed in each runtime mode. Two additional authoring tests exercised source parity, a shared-part edit and preservation of the previous resources after invalid input.

![Installed workshop showing a complete PIKO curved turnout and LGB branch on a 100 mm grid, with the original board outline and Show grid checked](images/garden-junction-grid.png)

Reproduce from the checkout with both versioned bundles in `dist/`.

```sh
.venv/bin/python -m trackplanner.catalog_db validate
QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests -q
TRACKPLANNER_CATALOG=file QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests -q
bash tools/gnome/verify_installed.sh geometry
```

Source identities for the LGB 2021 catalog and the G-LGB and O-RealTrax XTrackCAD 5.3.1GA parameter files, respectively, are SHA-256 `37084a8a34726a19a5c3edcfbef10667fb14518be5382502ba95aa8a093ba27f`, `e290f1b008e170b5414c3cafa4e46e513cf260482df2b48cb938cac3860a1295` and `996a16db4c72d2f9ff56f266cbf0ecf7a582a28c6fd9e7331eae04b9988db008`. The offline package contains independently constructed numerical geometry and Qt-drawn icons. [Parameter-file distribution](https://archive.ubuntu.com/ubuntu/pool/universe/x/xtrkcad/xtrkcad-common_5.3.1GA-1_all.deb)
