# QTrack future goals

These proposed QTrack features cover laying track, checking train fit, managing parts and exchanging plans. The local baseline is QTrack 0.8.1 at `2b19e78`, including its recorded desktop checks. [Roadmap and native platform targets](../ROADMAP.md)

**How to read the estimates.** Each rating covers the work beyond the QTrack baseline. **Low** means an existing data model and rendering or editing path can serve the feature. **Medium** adds a bounded tool, data set or file output. **High** requires a new representation, geometric algorithm, external format or target-specific delivery work. **Very high** combines several such dependencies or introduces an ongoing service. Estimates assume the scope named in each row. A single track family and a whole manufacturer's range have different costs.

## Editing and projects

QTrack already offers catalog search, exact pose input, group movement, pan, zoom, fit, grid, an explicit connector chooser and undo/redo per gesture. The library can rename and reopen plans, retain imported source bytes and save an editable working revision. [Desktop controls](../README.md#edit-a-layout) · [Editor commands](../trackplanner/editing.py) · [Library transactions](../trackplanner/library.py)

| Proposed feature | Difficulty | What QTrack would need |
| --- | --- | --- |
| Drag from catalog, snap on approach, repeat placement and flip handed parts | Medium | Preview compatible open endpoints under the pointer, resolve ties, and commit the existing attach command on drop. Pair mirrored catalog IDs and connector indices so flipping selects a real article. |
| Select a strand up to the next turnout, lock, delete, duplicate and copy between plans | Medium | Track selected IDs and lock state. Define where a strand stops at a branch. On paste, remap internal joints and profiles and report references that cross the selection. Apply each edit as one undo step. |
| Place labels and pin measurements | Medium | The development checkout measures straight-line and along-track distances in a temporary route dialog. Store label anchors and the chosen turnout branch so dimensions follow edits and survive reopening. |
| Bring in a tracing image or reference document | Medium | Store the local asset with the native project, support alignment and scale calibration, and recover it after moving the project to another machine. |
| Search, filter, sort and duplicate projects, with recoverable deletion | Medium | Extend library queries and UI, copy a working revision under a fresh identity and add trash/restore operations that retain the original import. |
| Autosave locally, reopen undo history and restore earlier states | High | Separate a recovery draft from explicit Save and preserved source bytes. Persist bounded revision history transactionally, expose restore points and exercise restart after an interrupted save. Cloud sync is a separate service goal below. |
| Guided practice and localized editor help | Medium | Package examples such as an oval, a station and a board with a siding. Tie instructions to actual commands, extract translatable UI strings and check units and translated labels in the installed desktop. |

## Track systems and geometry

Candidate catalog additions include TT, additional Z track, Gauge 1, and wooden and plastic toy railways. The working catalog has 904 part definitions across 42 system records, including separate Lionel FasTrack AC and DC records. It already stores manufacturer numbers and ordered connectors and filters by scale, gauge and circuit. Adding a family of straights and curves costs less than modeling a new moving mechanism. [System records](../catalog/systems.yaml) · [Turnout drawings and outstanding measurements](turnout-drawing-review.md) · [Manufacturer review and remaining track records](manufacturer-track-review.md) · [Earlier dimensional evidence](sectional-track-crosscheck.md) · [Authoring guide](qt-and-catalog-review.md)

| Proposed feature | Difficulty | What QTrack would need |
| --- | --- | --- |
| More manufacturers, scales, toy systems and transition pieces | Medium per family using existing geometry | Source dimensions and article numbers, model connector type and direction, author YAML/TOML records and regenerate SQLite and JSON. Check both matching and incompatible ends against fixtures, including toy pin/socket ends where applicable. |
| Special track such as turntables, transfer tables and configurable exits | High | Model moving alignment and valid travel paths separately from fixed connections. Record exit angles, board cutouts and the selected position. Verify that a vehicle can enter and leave only via aligned tracks. |
| Flex track drawn straight, by radius and angle, or freehand | High | Add per-instance centerline geometry, tangent handles, true length and minimum-radius evaluation. Preserve the drawn shape in native files and calculate material consumed. |
| Custom-cut straights, curves and turnouts retained in inventory | High | Retain the parent article, cut position and revised end geometry. Validate remaining turnout paths and give cut pieces distinct inventory identities. |
| Stretch an oval, extend a run and slide or insert a turnout | High | Find eligible connected runs, fit sets of real sectional lengths, preserve branches and show the replacement before committing it. Test closures where no exact combination fits. |
| Generate parallel track and crossovers | High | Add system-specific track spacing, paired curve radii and turnout combinations. Preview inner or outer offsets and verify end tangents, spacing and closure. |
| Route between two open ends around existing track | High | Search a bounded set of catalog curves, straights and optional flex segments using endpoint headings, elevation and collision tests. Show flex usage and unresolved constraints before applying. |

## Boards and elevations

The development checkout edits one polygonal outer board and closed inner openings. The board preview can follow trackbed margins and its control points remain editable. Flex geometry, bounded gap closure and helix design are available in the [construction workshop](construction-workshop.md). Its profiles measure rise over true route length and retain route-relative risers, piers, platforms and bridges. Bridge checks cover transverse crossings and coincident passes and report unknown dimensions explicitly. These capabilities supply starting measurements for more extensive construction tools. [Boundary editor](../trackplanner/editing.py) · [Current elevation and clearance scope](elevation-workshop.md)

| Proposed feature | Difficulty | What QTrack would need |
| --- | --- | --- |
| Draw rectangular, L-shaped or curved boards, round corners and add openings | Medium for point editing, High for curves and holes | Add canvas handles and exact edge dimensions to the polygon editor. Represent curved edges and closed inner contours, validating containment and intersections. |
| Generate a board around the track | High | Offset trackbed footprints by the selected margin, build a rectangular, orthogonal or organic outline, and let the user accept and reshape the result. Check narrow necks and internal openings. |
| Stack boards, group track into layers and construct a helix | High | Give boards stable identities and heights. Store repeated turns as distinct passes with entry and exit heights, then check rise per revolution, grade and deck clearance. QTrack currently rejects a route returning to the same fixed endpoint at a different height. [Current profile constraint](elevation-workshop.md#set-the-railhead-profile) |
| Set elevation anchors, distribute grades and place matching supports | High | Extend constant-grade profiles with intermediate fixed heights, propagate slopes across junctions, keep designated turnouts level and match catalog piers to required contact heights. Show conflicts when neighboring constraints disagree. |

## Plan checks

QTrack validates saved joints and profile continuity and calculates selected bridge and platform margins. A plan-wide checker would also need to inspect geometrically valid layouts for problems a builder can act on. [QTrack import validation](../trackplanner/importer.py) · [QTrack elevation calculations](../trackplanner/elevation.py)

| Proposed feature | Difficulty | What QTrack would need |
| --- | --- | --- |
| Findings from broader plan checks | Medium | Associate each finding with the affected parts, a measured value, a limit and a canvas marker. Group duplicates and retain ignored findings only while their cause applies. |
| Basic and precision geometry checks | Medium for sectional geometry, High with flex and scenery | Compare footprint to board edge, detect duplicate sections, unjoined coincident ends and missing system transitions. Use signed curvature for S-curves and flex radius, and add accessory-specific checks for backdrop and turntable placement. |
| Train-specific radius, usable length and operational checks | High | Store train length and minimum radius. Walk valid routes through stations and sidings, identifying runarounds, short reversing tails, missing staging or uncouplers, turnout orientation and reversing loops. Keep scale defaults available for plans without a roster. |
| Height, structure and swept-clearance checks | High | Sample actual route heights and curve overhang, intersect envelopes with neighboring tracks, bridges, portals and motor footprints above and below the board. Use rolling-stock and structure dimensions for grade transitions, pier fit and clearances. Report unknown inputs. |
| Preview, apply and undo a suggested repair | High | Generate a candidate layout, recheck nearby joints and grades and commit one undoable replacement. Candidate repairs include inserting a straight in an S-curve, easing a downgrade, increasing radius and leveling a turnout between ramps. |

### Milestone 1 joint inspection

In the development checkout, when **Save to library** or an export of the current layout fails an alignment check, the error identifies the recorded joint that blocked the operation. An imported plan can retain a misaligned connection. An intentionally open siding end has no recorded partner and is outside this check. [Joint import](../trackplanner/importer.py) · [Alignment checks](../trackplanner/editing.py) · [Library save](../trackplanner/library.py) · [Desktop export](../trackplanner/desktop.py)

The following limits are the defaults. **Edit → Preferences… → Layout** can change either for subsequent library saves and current-layout exports.

| Check | When to flag the recorded joint at default settings |
| --- | --- |
| Position | The straight-line distance between the two connector positions in plan view exceeds 0.0001 mm (0.0000001 m). This includes a sideways offset. |
| Direction | The two outward track directions at the joint differ from the expected 180° opposition by more than 0.000001°. The ends can occupy the same point and still fail this check. |

**Locate joint** brings both track ends into view and marks them with a labeled ring and square. The error identifies each part and connector and reports each discrepancy above its limit. The serializer scans recorded joints when saving or exporting the current layout. Ordinary edits skip this scan. Retrying after a repair validates the current snapshot.

For acceptance, import one layout with a 2 mm joint gap and another with coincident ends and a 1° heading error. Edit an unrelated part and verify that neither layout triggers a joint scan. Attempt a library save on the first layout and an export on the second. Each operation should fail with a selectable error that highlights the correct connector pair and reports the measured discrepancy. Disconnect and correctly reconnect each pair, then verify that retrying the original operation succeeds.

## Parts inventory

QTrack stores owned piece counts by qualified definition ID and shows the required, owned and missing pieces for each plan. Its catalogs contain article numbers, and its native layouts retain the dimensions of user-entered structures. These can feed a local build plan before any retail integration. [Counting placed track](../trackplanner/editing.py) · [Structure inputs](elevation-workshop.md#place-the-structures)

| Proposed feature | Difficulty | What QTrack would need |
| --- | --- | --- |
| Owned inventory, build list and shopping quantities | Medium | Track stock by qualified article, subtract owned pieces, account for pack sizes and show required, owned and missing quantities. Break out benchwork, track and scenery. Distinguish custom cuts from unopened stock. |

## Operations and visualization

The existing plan view and route side profile share measured geometry. A roster, running session, terrain surface and navigable 3D scene would each add a distinct capability. [Existing views](elevation-workshop.md)

| Proposed feature | Difficulty | What QTrack would need |
| --- | --- | --- |
| Manufacturer rolling stock, consists and named stations | High | Add dimensioned locomotive and car records, couple cars into ordered consists and associate platforms with named and numbered station tracks. Use the same lengths and radii in plan checks and driving. |
| Drive and shunt in 2D, explore reachable paths | High | Traverse the selected turnout path, provide speed, direction and stop controls, support coupling and uncoupling and track occupation. Test reversal, dead ends and moving tables with a short switching layout. |
| Synchronized 3D, saved camera views and photo export | High | Build meshes from existing centerlines, beds, profiles and board contours. Share coordinates and edits with the 2D view, and support inset, split and full views, camera bookmarks and image rendering. Evaluate graphics and bundle requirements on the native targets. |
| Cab and follow cameras, multiple moving trains and load/grade physics | Very high | Combine train traversal with camera poses, vehicle dynamics and simultaneous occupancy. Use documented physical assumptions and compare simulated runs over a measured grade with benchmark cases. |
| Scenery catalog, platform snapping and backdrops | High | Store scaled footprints, vertical extents, attachment rules and redistributable artwork. Place structures in both views, wrap backdrops around board edges and count material by stocked length. |
| Terrain, water, surfaces, roads and derived tunnels | Very high | Add an editable height surface, local brush operations and road profiles. Intersect rail elevations with terrain to locate tunnel entrances, derive flooded areas and check portal, bridge and road conflicts. |

## Opening plans from other programs

QTrack currently reads native snapshots and supported v3 `.trackapp` files. Each additional reader needs sample files with known dimensions, part-ID mapping, unit and orientation conversion, a preview of matched and unsupported records, and preservation of the original bytes. Verify each format independently. [QTrack exchange coverage](files-and-data.md#native-editing-and-exchange)

| Candidate reader | Difficulty | First verification case |
| --- | --- | --- |
| XTrackCAD `.xtc` | Medium for sectional track, High for wider fidelity | Read a turnout and its adjoining tracks with known endpoints. Extend to flex, elevations, layers, drawings and notes with separate fixtures. |
| AnyRail `.any` | High | Acquire examples from two file generations. Compare flex curvature, height, labels and area outlines. |
| WinTrack `.tra` | High | Resolve article IDs and complex turnout paths, then compare elevations, levels and board geometry. |
| Raily `.arf` | High | Match sectional parts and reconstruct hand-laid curves. Count unsupported drawings and accessories during preview. |
| 3rd PlanIt `.3pi` | High | Match switches by article or geometry and preserve connectivity and height. Mark approximated terrain and omitted scenery explicitly. |
| SCARM `.scarm` | High | Compare flex alignment, levels, roads and labels. Exercise incomplete scenery and large-file handling with bounded input sizes. |
| Legacy Windows `.glp` | High until legacy samples are available | Identify the file generation and units from known Windows layouts. Verify part placement and produce an explicit result for unrecognized records. |

## Services and platforms

QTrack’s installed desktop currently runs with IP networking restricted. Identity, hosting, retailer feeds and browser deployment would each require a separate scope and architecture decision. The native platform targets have their own packaging and acceptance criteria. [Desktop release roadmap](../ROADMAP.md#native-desktop-releases) · [QTrack offline design](offline-implementation.md#native-runtime)

| Proposed feature | Difficulty | What implementation would require |
| --- | --- | --- |
| Retail prices, shipping, set comparisons and cart handoff | High | Normalize retailer SKUs, pack contents, currency, freight and stock freshness. Compare fulfilled baskets, then support each participating retailer’s cart interface. Local price-file import could support offline budgeting independently. |
| Public plan link, forum embed, gallery, interactive preview and copy | High | Provide a read-only viewer with zoom, 3D and quantities, versioned published snapshots, attribution, visibility and revocation. Copying needs a fresh plan identity. |
| Accounts, cloud autosave and multi-device sync | Very high | Add identity, durable remote storage, offline change queues, conflict recovery and visible sync status. Keep the local library usable when disconnected. |
| Private or unlisted plans, invitations, roles and simultaneous editing | Very high | Enforce view/edit roles and revocation, reconcile concurrent edits to the same track or joint and expose presence and recoverable history. |
| Browser, tablet touch editing and phone viewing | High | A browser release needs a distinct delivery decision. Touch editing needs finger-sized hit targets, gesture arbitration and alternate controls for precise placement. Qualify small-screen viewing independently. |

## Additional catalog and construction goals

| Goal | Difficulty | What QTrack would need |
| --- | --- | --- |
| Fit elevated track to a catalog pier family | Medium | Compare required support heights with available piers and show which joint heights need adjustment. Exercise the workflow from a selected rail joint. |
| Import local pricing data | Medium | Define article ID, currency, pack quantity and date. Preview ambiguous matches and duplicate offers before updating local prices. |
| Add TOMIX and BTTB curved turnouts | Medium per supported geometry | Verify handedness, gauge, connector order and branch dimensions against manufacturer drawings. Check mirrored endpoints in both local catalogs. |
| Produce electrical plans | High, pending scope | Define the drawing first. A candidate scope is rail polarity, insulated gaps, feeders and electrical blocks tied to physical joints. Circuit compatibility metadata alone cannot determine a wiring diagram. |
| List construction items unavailable to order | Low once orderability data exists | Keep unmatched articles and quantities visible in a separate shopping-list group and include them in the exported build plan. |

## Deferred printing and drawing exports

These options are reserved for later consideration. The estimates and verification steps below apply if development resumes.

| Optional feature | Difficulty | What QTrack would need |
| --- | --- | --- |
| PNG plan export | Low | Render existing geometry offscreen at a chosen size with margins and a consistent background. Check that track extending past the board stays visible. |
| Full-size tiled PDF template | Medium | Map world units to physical page coordinates, paginate the board on A4, add registration and calibration marks and include openings. Verify a 100 mm reference in the PDF and across a page join on a print at 100%. |
| DXF cutting contours and construction sheets for ribs, risers and roadbed | High | Export closed board outlines and holes with explicit units. Derive section drawings from board, route and support dimensions. Verify contours and known distances in a second viewer before physical cutting. |
| Schematic control panel as printable PDF or Rocrail workspace | High | Convert connected routes into a grid diagram, preserve switch branches and map levels and usable block lengths. Export a panel with adjustable cell size and check the workspace in Rocview. Leave device address assignment to Rocrail. |
