# Files, catalogs, and plan format

[Project overview](../README.md) · [Application architecture](application-architecture.md) · [Offline implementation](offline-implementation.md)

For QTrack's catalogs, ordered connectors and native records, start at [Native compatibility](#native-compatibility). The deployment and browser-storage sections below describe the hosted planner used for exchange testing.

## Deployed files

These are public URL paths observed on November 27, 2026. The filenames identify the deployment inspected and can change with a new build. The nine JavaScript responses totaled 6,181,413 bytes before transfer compression. The HTML and entry assets reported a November 15, 2026 HTTP `Last-Modified` date.

| Path under `/app/` | Role |
| --- | --- |
| `/` | Entry HTML with the mount point and deferred scripts |
| `js/main-932ed9b2.26cafc20.js` | Webpack bootstrap, entry activation, and chunk loading coordination |
| `js/main-33cc77b3.24246a35.js` | Entry loader, Firebase adapter, UI controls, geometry types, drawing helpers, and keyboard definitions |
| `js/main-d91a9049.85faf6e6.js` | Application object, storage API, design and history, track definitions, spatial indexes, and drawing view |
| `js/main-e4317507.017acedb.js` | Screens, router, tools, storage adapters, and file download helper |
| `js/vendors-49d0a293.e91c1ff9.js`, `js/vendors-72fcc22f.fba43020.js` | Mapped compatibility modules, primarily core-js, with Backstack in the first file |
| `js/vendors-d2eb5610.1f40d874.js` | Mapped Firebase App, Analytics, and Installations modules, plus style-loader dependencies |
| `js/vendors-b929dfe8.9db51114.js` | Flatten geometry and interval-tree modules |
| `js/vendors-efdee510.9d238a43.js` | Mapped Lit, Navigo, Hammer.js, webapp-menu, transformation, lifecycle, IndexedDB helpers, and other vendor modules |
| `main-932ed9b2.css` | App styles and references to four local SVG assets |
| `5b691b75d1b575f7a94a.png` | Favicon |
| `manifest.902b97a80ba2046752e58ea3715211a1.json` | Install metadata with standalone display, `/app/` start URL and scope, and seven PNG icons |
| `track-libraries/_index.json`, `track-libraries/<id>` | Catalog index and extensionless catalog documents |

The stylesheet references `2c4266bf1a97d1337578.svg`, `83bdffb5935beaf5fc89.svg`, `a7fbb7f5e5a13ff31773.svg`, and `b189cfa9922c4b680490.svg`. The shell separately loads Montserrat from Google Fonts. Manifest icons resolve to seven local PNGs, and the manifest supplies launch metadata. The browser showed zero registered service workers and no Cache Storage entries during the hosted tests.

## Source module map

Inline Webpack source maps provide the following original module names. They describe the browser build and give starting points for tracing behavior. The full repository layout, build scripts, dependency lockfile, tests, and deployment configuration remain unverified.

| Concern | Source map paths relative to `src/scripts/` |
| --- | --- |
| Startup and navigation | `app-loader-with-polyfills.js`, `app-loader.js`, `App.js`, `router.js`, `screens/factory.js`, `screens/Screen.js` |
| Screens | `screens/Home.js`, `screens/NewScale.js`, `screens/NewTrack.js`, `screens/Layout.js`, `screens/ShoppingList.js`, `screens/Settings.js`, `screens/KeyboardHelp.js`, `screens/About.js` |
| State and track definitions | `Design.js`, `History.js`, `DefinitionCollection.js`, `PartDefinition.js`, `Part.js`, `Track.js`, `SectionalTrack.js`, `TrackConnector.js`, `TrackNetwork.js` |
| Geometry and drawing | `geometry/`, `RangeTree2d.js`, `PointTree.js`, `View.js`, `Grid.js`, `DrawStyle.js`, `getThumbnail.js` |
| Editing and interaction | `tools/DefaultTrackTool.js`, `tools/MoveTool.js`, `tools/MoveSnapHelper.js`, `tools/RotateTool.js`, `tools/DragAddPartTool.js`, `tools/DefaultBoundaryTool.js`, `controls/`, `keyboardShortcuts.js` |
| Persistence and external services | `LocalStorageAPI.js`, `storage/LocalStore.js`, `storage/FetchItemStore.js`, `saveToFile.js`, `Settings.js`, `firebase.js`, `showFeedbackForm.js` |

Source maps also identify SVG icons under `src/icons/` and control styles alongside their JavaScript modules. The loader imports styles from `src/styles/`.

## Track catalogs

The catalog index is an array of records with `id`, `label`, `scale`, and `manufacturer`. The new-layout wizard filters it by scale. Opening a design fetches each ID it references from `/app/track-libraries/<id>`. In this deployment those files are extensionless, served as text, and parsed as JSON by the client. Each has an `items` array and library metadata including `id`, `scale`, `manufacturer`, `label`, and `outlineWidth`.

All 14 indexed documents returned valid JSON on inspection. They contained 363 definition records in total, including any hidden or deprecated records.

| Scale | Catalog IDs and definition counts |
| --- | --- |
| G | `g-lgb` (21) |
| HO / OO | `ho-atlas-c100` (21), `ho-bachmann-eztrack-steel-alloy` (11), `ho-bachmann-eztrack` (23), `ho-hornby` (31), `ho-kato-unitrack` (26), `ho-peco-c100` (17) |
| N | `n-atlas-c80` (18), `n-bachmann-eztrack` (26), `n-kato-unitrack` (61), `n-peco-c80` (14) |
| O | `o-lionel-fastrack` (44) |
| T | `t-eishindo` (18) |
| Z | `z-rokuhan` (32) |

Definitions use `straight`, `curve`, `turnout`, or `complex` in those catalogs. A straight defines a length. A curve defines radius and angle. A turnout describes throat, closed, and thrown paths. A complex part can specify segments and endpoints explicitly. A definition can also include a drawn outline, decorations, a manufacturer number, and visibility or deprecation metadata. The client merges library defaults into each definition and forms its identifier as `<library-id>.<item-id>`. Preserve those identifiers and connector indices for any catalog that claims compatibility with existing plans.

## Browser storage

| `localStorage` key | Contents |
| --- | --- |
| `designs/_index.json` | JSON metadata array with string ID, name, scale, creation time, and modification time |
| `designs/_nextid` | Incrementing design ID counter |
| `designs/<id>` | Design JSON for one plan |
| `thumbnails/<id>` | PNG thumbnail as a data URL |
| `settings` | JSON for unit display and grid size |

The deployed editor uses `localStorage` for plan data despite the presence of Firebase-related IndexedDB databases. Each browser origin has its own storage. Export from the hosted editor and open a supported file directly in the native viewer. Phase 1 keeps the imported model in memory. [Web Storage behavior](https://developer.mozilla.org/en-US/docs/Web/API/Window/localStorage)

## Portable plan contract

`.trackapp` is UTF-8 JSON in the inspected export. The editor downloads it with an `application/json` Blob. The following describes the version 3 shape and the sectional part records found in the deployed catalogs.

| Field | Meaning |
| --- | --- |
| `version` | Format version. The serializer emits `3`. |
| `lastModifiedDate` | Optional ISO timestamp. A newly created plan may have no timestamp when first exported. |
| `boundary` | Ordered `[x, y]` vertices in meters |
| `libraries` | Catalog IDs needed to resolve part definitions |
| `parts` | Sectional records shaped as `[partId, definitionId, x, y, rotationDegrees]`, with positions in meters |
| `connections` | Joint records shaped as `[partAId, connectorAIndex, partBId, connectorBIndex]`. Serialization emits each joint once. |

An observed N-scale plan exported one part as `[1, "n-atlas-c80.S-127", 0, 0, 0]` and referenced `n-atlas-c80` in `libraries`. The file contains neither the definition geometry nor the thumbnail and settings. The design name travels in the filename. On import the app derives the display name from the filename and the scale label from the first library ID, creates a new browser record, and opens the editor.

The deployed reader treats a missing version as version 1 and has a version 2 branch that removes the extra second item from each part record before the normal parse. It rejects versions above 3. The browser round-trip used a version 3 file. Older formats and complex imports should be checked with representative fixtures before compatibility is claimed.

## Native Phase 1 catalog and reference export

Phase 1 accepted version 3 and resolved the Atlas straight from the packaged catalog. Revision `atlas-straight-1` covers `n-atlas-c80.S-127` (Atlas 2501). Its centered axis is 0.127 m long, using five inches × 0.0254 m/in. The independent numeric definition uses 0.016 m outline width and 0.009 m rail gauge. Local connector 0 is at (+0.0635, 0) and connector 1 is at (−0.0635, 0). The hosted connected export verifies that ordering after rotation. The native rails and outline are drawn from these dimensions. [Atlas part specification](https://shop.atlasrr.com/p-1261-n-5-straight-track-6-pcs.aspx)

The [disposable reference file](../tests/fixtures/atlas-pair.trackapp) was generated in the hosted UI on November 27, 2026. In a fresh N-scale Atlas Code 80 layout, a five-inch straight was added, rotated by dragging, and extended at its negative-axis end with **Add Track → Add Straight Track → 5 in Straight**. **Menu → Export to File** produced the retained bytes. Only this public test layout is included. The repository ignores other `.trackapp` files. [Expected and observed geometry](phase-1-review.md#reference-layout)

The native import limit is 8 MiB and coordinate magnitudes are limited to 10⁹ m to keep world-to-view calculations within a useful floating-point range. Format, geometry and index errors are reported before the current plan is replaced. Catalog coverage beyond the one listed definition and earlier file versions are outside Phase 1.

## Native compatibility

Version 3 is verified with two disposable hosted exports. The working catalog revision is `sectional-19`. [Sectional-19 articles and fixtures](catalog-qualification-sectional-19.md). [Atlas branch, PECO templates and indexed adapters](catalog-qualification.md). [Indexed transition and wooden interfaces](indexed-track-interfaces.md) · [Earlier articles and measured route geometry](phase-6-catalog.md). Its manifest records both resource hashes. The [turnout drawings](turnout-drawing-review.md) and [earlier manufacturer review](manufacturer-track-review.md) identify the sources of the new geometry and the [Source catalog review](source-catalog-review.md) maps the source systems. The table lists the original 17 hosted endpoint fixtures. The [PIKO G-Track table](piko-g-track.md#sectional-dimensions) covers the 27 native PIKO definitions. The LGB and O sets have a separate [coverage table](sectional-track-crosscheck.md). Connector indices start at zero. Geometry uses Cartesian meters about the exported placement origin, followed by counterclockwise rotation and translation. [Packaged dimensions](../trackplanner/catalog.json) · [Independent geometry construction](../trackplanner/catalog.py)

| Full definition ID | Verified routes and dimensions | Local connector order |
| --- | --- | --- |
| `n-atlas-c80.S-127` | 127 mm straight | Positive x, negative x |
| `n-atlas-c80.C-248-30` | 247.65 mm radius, clockwise 30° arc about (+247.65 mm, 0) from 195° to 165° | Lower end, upper end |
| `n-atlas-c80.T-4L` | 127 mm straight route, left branch starting at x = −45.5 mm with a 345.88 mm radius and 15° sweep, then straight to (+61.41, +16.44) mm | Throat, straight exit, branch exit |
| `n-atlas-c80.X-90` | Two diagonal through routes, endpoints at ±44.9 mm along both axes | Upper left, lower right, lower left, upper right |
| `n-kato-unitrack.S-62` | 62 mm straight | Positive x, negative x |
| `n-kato-unitrack.S-64` | 64 mm straight | Positive x, negative x |
| `o-lionel-fastrack.S-127`, `.S-254` | Lionel half and full straights, 5 and 10 in | Positive x, negative x |
| `o-lionel-fastrack.S-127-U`, `.S-254-P` | 5 in uncoupling and 10 in terminal straight sections | Positive x, negative x |
| `o-lionel-fastrack.C-457-45`, `.C-457-23` | O36 family, 18 in radius, 45° and 22.5° | Lower end, upper end |
| `o-lionel-fastrack.C-610-30`, `.C-610-15` | O48 family, 24 in radius, 30° and 15° | Lower end, upper end |
| `ho-hornby.S-168` | Hornby OO straight, 168 mm | Positive x, negative x |
| `ho-hornby.T-C2-L`, `.T-C2-R` | Left and right curved points. Both routes use a 438 mm radius. The 22.5° route starts with a 67 mm straight lead. The other route sweeps 33.75°. | Shared throat [0], closed exit [1], shared throat [2], thrown exit [3] |

The browser groups tracks by scale, electrical circuit, function and product series or curve family. The tree shows names, dimensions and manufacturer numbers. Its thumbnail and enlarged symbol use the same rail and bed polylines as the layout. The N and OO sets have two running rails. Lionel FasTrack has a center rail and a 1¼ in outer running gauge. The terminal and uncoupling symbols show the straight track geometry. Their names distinguish their accessory functions. [Lionel gauge](https://myos.lionel.com/faq)

Hornby describes the left curved point as R8074 and the right as R8075. The hosted catalog assigns R8075 to both, so display numbers follow Hornby and exchange retains the hosted IDs. The browser lists the manufacturer's OO scale, with 16.5 mm running gauge. A joint on either throat index occupies the shared physical connector. [Hornby left curved point](https://uk.hornby.com/products/left-hand-curved-point-r8074) · [Hornby right curved point](https://uk.hornby.com/products/right-hand-curved-point-r8075)

The ordered coordinates in the catalog regression fixture were measured by importing all 17 public IDs at the origin, with zero rotation, in a disposable hosted planner session. Portable tests compare every endpoint within 10⁻¹² m. The two existing N layouts retain their saved IDs and joints. The editable connection filter matches scale, rail count, power system, gauge and any declared connector profile, including the existing mixed Atlas–Kato layouts. Physical joiners, power or uncoupling operation and rolling-stock clearance require separate checks. [Hosted endpoint measurements](../tests/fixtures/catalog-endpoints.json) · [Portable tests](../tests/test_catalog_db.py)

| Catalog storage | Revision and verified coverage |
| --- | --- |
| Embedded SQLite (default) | Schema 6, `sectional-19`. Both hosted N-scale fixtures and all 982 definition IDs resolve in-process. |
| Packaged JSON | The same 982 definitions, system metadata, routes and ordered endpoints. Both backends reopen each other's saved revisions. A missing or invalid database selects JSON with a visible backend indicator. |

Maintain system metadata in [YAML](../catalog/systems.yaml) and sectional dimensions in the [TOML parts tables](../catalog/parts). Regenerate both runtime formats with the [catalog authoring command](../tools/catalog_records.py). The install places both catalog resources in the version's `packages/trackplanner/` directory. The writable library remains under Qt AppDataLocation. [Catalog manifest](../trackplanner/catalog-manifest.json) · [Catalog validation and installed verification](phase-4-review.md)

The two original N-scale libraries use a 9 mm rail gauge. Native trackbed widths are 16 mm for Atlas and 25 mm for Kato. The rails and beds are original dimensional drawings. Catalog identifiers, numeric dimensions and ordered endpoints are interoperability facts from the hosted catalogs and test layout. Arc samples span at most one degree. Manufacturer artwork, turnout mechanisms and decorative details are outside this representation.

The mixed fixture was produced on November 27, 2026 in a fresh hosted browser context. A disposable seed supplied the five-vertex board and positioned representative parts. The hosted editor loaded both N-scale libraries. Its Add Track controls attached Kato straights to the Atlas curve, turnout and crossing. Menu → Export to File produced the retained nine-part download. The fixture SHA-256 is `a8ec977fc790dd23454184b25eaf82e421687cf463f93a26af086d0dd1fb1f77`. Both original exports are retained as byte-preserving fixtures. [Mixed hosted export](../tests/fixtures/mixed-junction.trackapp) · [Earlier straight pair](../tests/fixtures/atlas-pair.trackapp)

Expected transforms and joint identities come from the export. Ordered connector coordinates and analytic world-space centerlines were measured in the running hosted editor before closing it. The measurement file SHA-256 is `f6b6aabc85bddc927c49c8db4b251648acc536d5137880643d144e018c5cf7d6`. The native comparison uses these values independently of the packaged definitions. Earlier formats, other definition IDs and other scales have no native compatibility claim. [Hosted geometry measurements](../tests/fixtures/mixed-geometry.json) · [Native acceptance evidence](phase-2-review.md)

## Native editing and exchange

| Direction or operation | Verified coverage |
| --- | --- |
| Hosted v3 → native inspection and library | Both hosted N-scale fixtures and their six definitions. Import retains source bytes. The edited nine-part mixed fixture and its recovered original passed the restart check. |
| Native creation and editing | Placement uses full definition IDs, meter coordinates and counterclockwise degrees. Snap uses the saved connector order and each connector's outward tangent. Moving or rotating one track carries its connected group. |
| Native v3 → hosted planner → v3 | One five-vertex design with one Atlas X-90 and two Kato S-62 tracks. Stable IDs, positions, angles, indexed joint and shopping quantities matched. The hosted output reversed the order of the undirected joint. The native parser reopened the returned bytes. |
| Earlier format versions and other definitions | Unverified. Hosted export coverage for the other four packaged definitions remains unverified. |

The personal inventory also lives in `plans.sqlite3`. One stock row stores the owned piece count for a qualified definition ID. All plans in that library read the same stock. Plan exports contain only the plan. The joint-warning thresholds, catalog exclusions and startup scale are per-user display settings. The saved gap limit is in meters and the heading limit is in degrees.

The library keeps the original input in `plans.source`. Working revisions and count changes commit together. Source paths recorded on new imports protect the original from an export overwrite. For earlier library rows the writer recognizes the original bytes. New native layouts retain their first save for recovery. The exchange file contains v3 plan data. Editor history, the library label and backup bytes stay local. [Phase 3 walkthrough, fixture hashes and tolerances](phase-3-review.md) · [Serializer](../trackplanner/editing.py) · [Library transactions](../trackplanner/library.py)


## Native elevation snapshots

A sectional elevation plan without board openings saved as a native library revision or `.trackplan` copy contains `nativeVersion: 1`, a `layout` object with the ordinary 2D version 3 records, and a `profiles` array. Each named profile retains ordered `[part ID, entry connector, exit connector]` legs, start/end railhead elevations and route-relative structures in meters. JSON null records an unavailable optional measurement. Import resolves every leg and checks connectivity, shared heights and structural bounds before replacing the view. Existing flat plans keep their v3 representation. Explicit 2D export omits the native fields. [Workflow and example](elevation-workshop.md) · [Profile decoder](../trackplanner/elevation.py) · [Native and flat serialization](../trackplanner/editing.py)


### Native construction records

A plan with board openings or flex uses `nativeVersion: 2`. It retains the `layout` and `profiles` fields and adds two arrays. Each entry in `openings` is a closed inner contour in world meters. The last vertex connects to the first. The importer validates each contour and its containment in the outer board.

Each `flex` row is `[part ID, shape, dimensions]`. Its matching placement in `layout.parts` supplies the origin, rotation and catalog reference for track system, gauge and width. The shape supplies the actual geometry and material length. Connector 0 starts the centerline and connector 1 ends it.

| Shape | Local dimensions |
| --- | --- |
| `straight` | Length in meters along +X |
| `arc` | Centerline radius in meters and signed sweep in degrees, starting along +X |
| `freehand` | Six meter values giving the first control point, second control point and end of a cubic Bézier relative to its start |

Helix turns use ordinary indexed joints between distinct arc instances. The upper deck dimensions travel with their route profile. The library and native copy preserve the whole design. V3 export rejects openings and flex before writing the destination. [Construction example](examples/helix-board.trackplan) · [Editing and exchange](construction-workshop.md)

### Room and electrical references

A plan with room and wiring records uses `nativeVersion: 3`. Its `references` object carries a room survey in millimetres, explicitly wired section IDs, insulated rail terminals and named feeder pairs. The ordinary 2D track records remain inside `layout`. Native import resolves every wired section and terminal before installing the plan. Flat v3 export directs these plans to native storage. [Offline reference examples and circuit semantics](offline-references.md)

### Annotations, tracing and locks

A project with connector labels, pinned measurements, a tracing image or locked track sections uses `nativeVersion: 4`. Its `layout`, `profiles`, `openings`, `flex` and optional `references` records retain their existing meanings. The reader also accepts flat version 3 exchange files and native versions 1 through 3.

| Field | Stored information |
| --- | --- |
| `labels` | Each row gives a stable part ID, connector index and label text. |
| `pins` | Each row gives the distance mode (`direct` or `along`) and the ordered route as part ID, entry and exit triples. Readings are calculated in meters from the current geometry and formatted in the active display unit. |
| `tracing` | A base64-encoded RGBA PNG, its source basename, the board position of the upper-left corner in meters, rotation in degrees, two calibration points in image pixels, and the corresponding known distance in meters. A null value indicates no tracing. |
| `locked` | Sorted, unique IDs of existing track sections. |

**Save to library** and **Save native copy as…** retain these records. Flat `.trackapp` export directs the user to native storage when any are present. The original import bytes remain recoverable through the library. [Desktop workflows, measurements and relocation results](editor-annotations.md)

### Train profiles

A plan with a roster uses `nativeVersion: 5`. The `trains` array stores unique names, a dimension source, and `vehicles` in locomotive-first order. Each vehicle value is its coupled model length in metres. Optional `radius`, `height`, `width` and `wheelbase` are model metres and accept null for unknown dimensions. The existing geometry and project records retain their meanings. Old plans can use a gauge-based estimate without adding native records. The selected train, turnout settings and vehicle occupancy are session state. [Train workshop and switching example](train-workshop.md)
