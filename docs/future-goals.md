# QTrack future goals

These proposed QTrack features cover laying track, checking train fit, managing parts and exchanging plans. The roadmap identifies the next implementation work. The completed-workflow record describes the current development checkout and its verified release baseline. [Roadmap](../ROADMAP.md) · [Completed workflows](completed-workflows.md)

**How to read the estimates.** Each rating estimates the additional work for the scope in its row. **Low** means an existing data model and rendering or editing path can serve the feature. **Medium** adds a bounded tool, data set or file output. **High** requires a new representation, geometric algorithm, external format or target-specific delivery work. **Very high** combines several such dependencies or introduces an ongoing service. Estimates assume the scope named in each row. A single track family and a whole manufacturer's range have different costs.

## Editing and projects

QTrack already offers catalog search, exact pose input, group movement, pan, zoom, fit, grid, an explicit connector chooser and undo/redo per gesture. The library can rename and reopen plans, retain imported source bytes and save an editable working revision. [Desktop controls](../README.md#edit-a-layout) · [Editor commands](../trackplanner/editing.py) · [Library transactions](../trackplanner/library.py)

| Proposed feature | Difficulty | What QTrack would need |
| --- | --- | --- |
| Flip handed parts during placement | Medium | Extend the existing placement preview to pair mirrored catalog IDs and connector indices so flipping selects a real article. |
| Select and lock a strand up to the next turnout | Medium | Extend the existing instance selection and group commands. Define where a strand stops at a branch and how locks affect moving, copying and deleting its sections. |
| Place labels and pin measurements | Medium | The development checkout measures straight-line and along-track distances in a temporary route dialog. Store label anchors and the chosen turnout branch so dimensions follow edits and survive reopening. |
| Bring in a tracing image or reference document | Medium | Store the local asset with the native project, support alignment and scale calibration, and recover it after moving the project to another machine. |
| Search, filter, sort and duplicate projects, with recoverable deletion | Medium | Extend library queries and UI, copy a working revision under a fresh identity and add trash/restore operations that retain the original import. |
| Autosave locally, reopen undo history and restore earlier states | High | Separate a recovery draft from explicit Save and preserved source bytes. Persist bounded revision history transactionally, expose restore points and exercise restart after an interrupted save. Cloud sync is a separate service goal below. |
| Guided practice and localized editor help | Medium | Package examples such as an oval, a station and a board with a siding. Tie instructions to actual commands, extract translatable UI strings and check units and translated labels in the installed desktop. |

## Track systems and geometry

Candidate catalog additions include TT, additional Z track, Gauge 1, and wooden and plastic toy railways. The working catalog has 932 part definitions across 42 system records, including separate Lionel FasTrack AC and DC records. It already stores manufacturer numbers and ordered connectors and filters by scale, gauge and circuit. Adding a family of straights and curves costs less than modeling a new moving mechanism. [System records](../catalog/systems.yaml) · [Turnout drawings and outstanding measurements](turnout-drawing-review.md) · [Manufacturer review and remaining track records](manufacturer-track-review.md) · [Earlier dimensional evidence](sectional-track-crosscheck.md) · [Authoring guide](qt-and-catalog-review.md)

| Proposed feature | Difficulty | What QTrack would need |
| --- | --- | --- |
| More manufacturers, scales, toy systems and transition pieces | Medium per family using existing geometry | Source dimensions and article numbers, model connector type and direction, author YAML/TOML records and regenerate SQLite and JSON. Check both matching and incompatible ends against fixtures, including toy pin/socket ends where applicable. |
| Special track such as turntables, transfer tables and configurable exits | High | Model moving alignment and valid travel paths separately from fixed connections. Record exit angles, board cutouts and the selected position. Verify that a vehicle can enter and leave only via aligned tracks. |
| Custom-cut straights, curves and turnouts retained in inventory | High | Retain the parent article, cut position and revised end geometry. Validate remaining turnout paths and give cut pieces distinct inventory identities. |
| Stretch an oval, extend a run and slide or insert a turnout | High | Find eligible connected runs, fit sets of real sectional lengths, preserve branches and show the replacement before committing it. Test closures where no exact combination fits. |
| Generate parallel track and crossovers | High | Add system-specific track spacing, paired curve radii and turnout combinations. Preview inner or outer offsets and verify end tangents, spacing and closure. |

## Boards and elevations

The development checkout edits one polygonal outer board and closed inner openings. The board preview can follow trackbed margins and its control points remain editable. Flex geometry, bounded gap closure and helix design are available in the [construction workshop](construction-workshop.md). Its profiles measure rise over true route length and retain route-relative risers, piers, platforms and bridges. Bridge checks cover transverse crossings and coincident passes and report unknown dimensions explicitly. These capabilities supply starting measurements for more extensive construction tools. [Boundary editor](../trackplanner/editing.py) · [Current elevation and clearance scope](elevation-workshop.md)

| Proposed feature | Difficulty | What QTrack would need |
| --- | --- | --- |
| Round corners and draw curved board edges | High | Extend the polygon and opening editor with curved boundaries. Preserve dimensions and check containment and intersections when editing an arc. |
| Generate an orthogonal board outline | High | Extend the rectangular and track-following presets to stepped outlines with right-angle edges. Verify the chosen margin at inside corners, narrow necks and openings. |
| Stack boards and group track into layers | High | Give boards stable identities and heights. Keep track, openings and structures associated with the correct board when moving between layers. Preserve the existing helix turn profiles and clearance measurements. |
| Set elevation anchors, distribute grades and place matching supports | High | Extend constant-grade profiles with intermediate fixed heights, propagate slopes across junctions, keep designated turnouts level and match catalog piers to required contact heights. Show conflicts when neighboring constraints disagree. |

## Deferred Kato T-TRAK modules

If module work resumes, generate the 308 × 305 mm single Kato module with a 20-000 and a 20-040 on each of its two routes. Record the source, footprint, access requirements, individual sections, joints and mating ends. Save and reopen the module, verify both 310 mm runs and their edge offsets, and check the position and heading of each mating end against the specification before joining neighboring modules. [Module reference](source-catalog-review.md#data-for-future-phases)

## Optional milestones

**Milestone 4 — Check a layout against its trains.** Start with sectional track, a long and a short train, and a turnout. Check that only the long train exceeds the siding length and that each train follows the selected branch. Preview, apply and undo one repair. After verifying traversal, exercise shunting in 2D. Extend the checks to flex curvature and stacked clearance. [Plan checks](#plan-checks) · [Operations](#operations-and-visualization)

**Milestone 5 — Import layouts from other programs.** Start with an XTrackCAD turnout, adjoining sections and one known unsupported record. Record expected articles, coordinates and headings independently of the reader. Compare the imported endpoints, identify unsupported records in the preview and verify that the original bytes can be recovered. Qualify flex, elevations and layers with separate fixtures. [Reader backlog](#opening-plans-from-other-programs)

## Plan checks

QTrack validates saved joints and profile continuity and calculates selected bridge and platform margins. A plan-wide checker would also need to inspect geometrically valid layouts for problems a builder can act on. [QTrack import validation](../trackplanner/importer.py) · [QTrack elevation calculations](../trackplanner/elevation.py)

| Proposed feature | Difficulty | What QTrack would need |
| --- | --- | --- |
| Findings from broader plan checks | Medium | Associate each finding with the affected parts, a measured value, a limit and a canvas marker. Group duplicates and retain ignored findings only while their cause applies. |
| Basic geometry checks | Medium | Available on demand for board boundaries and openings, duplicates, unjoined coincident ends and missing transitions. [Fixtures and acceptance](../ROADMAP.md#phase-6-lay-check-and-export-a-plan) |
| Precision geometry checks | High with flex and scenery | Use signed curvature for S-curves and flex radius, and add accessory-specific checks for backdrop and turntable placement. |
| Train-specific radius, usable length and operational checks | High | Store train length and minimum radius. Walk valid routes through stations and sidings, identifying runarounds, short reversing tails, missing staging or uncouplers, turnout orientation and reversing loops. Keep scale defaults available for plans without a roster. |
| Height, structure and swept-clearance checks | High | Sample actual route heights and curve overhang, intersect envelopes with neighboring tracks, bridges, portals and motor footprints above and below the board. Use rolling-stock and structure dimensions for grade transitions, pier fit and clearances. Report unknown inputs. |
| Preview, apply and undo a suggested repair | High | Generate a candidate layout, recheck nearby joints and grades and commit one undoable replacement. Candidate repairs include inserting a straight in an S-curve, easing a downgrade, increasing radius and leveling a turnout between ramps. |

### Milestone 1 joint inspection

The implemented joint inspection workflow, default limits, fixtures and repair checks are recorded with the completed milestones. [Measurement and joint repair](completed-workflows.md#milestone-1-measure-track-and-locate-a-failed-joint)

## Parts inventory

Personal inventory already reports required, owned and missing individual sections for each plan. A broader build list could group track, benchwork and scenery quantities and identify custom-cut sections separately. [Current stock workflow](../README.md#count-stock-and-shortages)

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

QTrack’s installed desktop currently runs with IP networking restricted. Identity, hosting and browser deployment would each require a separate scope and architecture decision. The native platform targets have their own packaging and acceptance criteria. [Native desktop targets](#native-desktop-releases) · [QTrack offline design](offline-implementation.md#native-runtime)

| Proposed feature | Difficulty | What implementation would require |
| --- | --- | --- |
| Public plan link, forum embed, gallery, interactive preview and copy | High | Provide a read-only viewer with zoom, 3D and quantities, versioned published snapshots, attribution, visibility and revocation. Copying needs a fresh plan identity. |
| Accounts, cloud autosave and multi-device sync | Very high | Add identity, durable remote storage, offline change queues, conflict recovery and visible sync status. Keep the local library usable when disconnected. |
| Private or unlisted plans, invitations, roles and simultaneous editing | Very high | Enforce view/edit roles and revocation, reconcile concurrent edits to the same track or joint and expose presence and recoverable history. |
| Browser, tablet touch editing and phone viewing | High | A browser release needs a distinct delivery decision. Touch editing needs finger-sized hit targets, gesture arbitration and alternate controls for precise placement. Qualify small-screen viewing independently. |

## Additional catalog and construction goals

| Goal | Difficulty | What QTrack would need |
| --- | --- | --- |
| Fit elevated track to a catalog pier family | Medium | Compare required support heights with available piers and show which joint heights need adjustment. Exercise the workflow from a selected rail joint. |
| Add TOMIX and BTTB curved turnouts | Medium per supported geometry | Verify handedness, gauge, connector order and branch dimensions against manufacturer drawings. Check mirrored endpoints in both local catalogs. |
| Produce electrical plans | High, pending scope | Define the drawing first. A candidate scope is rail polarity, insulated gaps, feeders and electrical blocks tied to physical joints. Circuit compatibility metadata alone cannot determine a wiring diagram. |

## Deferred printing and drawing exports

Whole-plan PNG export is available in the development checkout. The printing and drawing formats below remain optional. [PNG workflow and acceptance](plan-inspection.md#export-the-whole-plan-as-png)

| Optional feature | Difficulty | What QTrack would need |
| --- | --- | --- |
| Full-size tiled PDF template | Medium | Map world units to physical page coordinates, paginate the board on A4, add registration and calibration marks and include openings. Verify a 100 mm reference in the PDF and across a page join on a print at 100%. |
| DXF cutting contours and construction sheets for ribs, risers and roadbed | High | Export closed board outlines and holes with explicit units. Derive section drawings from board, route and support dimensions. Verify contours and known distances in a second viewer before physical cutting. |
| Schematic control panel as printable PDF or Rocrail workspace | High | Convert connected routes into a grid diagram, preserve switch branches and map levels and usable block lengths. Export a panel with adjustable cell size and check the workspace in Rocview. Leave device address assignment to Rocrail. |

## Native desktop releases

Native Windows, macOS and ARM64 Linux releases are requested future targets. Portability work can start from the current editor independently of the feature milestones. The shared Python model, Qt Widgets UI, packaged catalogs and local file formats already provide the common application. The present builder selects Linux shared objects and enforces Ubuntu 26.04 x86_64. The installer relies on XDG directories, POSIX file locks and symbolic links. Each port needs a target-native runtime and an installation lifecycle suited to its OS. [Current builder](../tools/package/build.py) · [Current installer](../tools/package/manage.py) · [Existing portability notes](offline-implementation.md#portability)

| Native target | Difficulty and work required | Acceptance on target |
| --- | --- | --- |
| Ubuntu 26.04 Linux amd64 (x86_64), GNOME Wayland | **Low for routine release qualification.** The frozen 0.9.0-rc.1 bundle passed installed upgrade and offline checks. Maintain the pinned bundle, checksums, desktop launcher and upgrade path as shared features and dependencies evolve. [Installed QTrack upgrade results](releases/0.9.0-rc.1.md#package-and-qualification) | On Ubuntu 26.04 amd64, install and upgrade the bundle, reopen existing plans under SQLite and JSON, and repeat the installed GUI and socket-trace checks for each candidate. |
| Windows 10 and Windows 11, x86_64 | **High.** Build a native x64 executable and offline installer with Python, PySide6, the Windows Qt platform plugin and required DLLs. Use per-user application data and handle file locks during upgrade. Establish a Windows 10 baseline supported by the entire bundle. Qt lists Windows 10 1809+ for 6.12 and identifies 6.12 as its last series supporting Windows 10, so future dependency upgrades need a Windows 10 compatibility decision. [Qt 6.12 desktop platforms](https://doc.qt.io/qt-6.12/supported-platforms.html) | Install and launch on clean **Windows 10 x64 and Windows 11 x64 separately**. Exercise native file dialogs, a path containing spaces and non-ASCII characters, display scaling, upgrade and uninstall with the plan library preserved. |
| macOS, Apple silicon (arm64) | **High.** Package a Finder-launchable application with the Cocoa plugin, embedded runtime and catalogs. Prepare signing and notarization for public distribution. Supply arm64 builds of Python, Qt and each bundled native dependency. Set the minimum macOS version from the assembled bundle. [Qt platform matrix](https://doc.qt.io/qt-6.12/supported-platforms.html) · [Apple distribution guide](https://developer.apple.com/documentation/xcode/packaging-mac-software-for-distribution) | Launch the installed app from Finder offline on Apple silicon and confirm the executable and loaded libraries run natively. Check Retina rendering, standard shortcuts, file dialogs and library recovery after replacing the app. For public distribution, check Gatekeeper on a clean Mac. |
| Linux ARM64 (aarch64) | **Medium.** Reuse the Linux installation flow, supply ARM64 Python, Qt/PySide6 and Wayland libraries, and make architecture detection, manifests and filenames target-specific. Ubuntu GNOME Wayland is the proposed first desktop. Select the release after checking wheel availability and glibc compatibility. [Linux build inputs](../tools/package/build.py) · [Qt ARM desktop reference](https://doc.qt.io/qt-6.12/supported-platforms.html) | Install on a real ARM64 desktop with networking disabled, launch from GNOME, check native architecture and exercise pan, zoom and the elevation workshop. Repeat the upgrade and offline socket checks used for amd64. |

For each port, open the same [mixed-track layout](../tests/fixtures/mixed-junction.trackapp) and [garden overpass](examples/garden-overpass.trackplan), edit and save locally, restart and reopen with both catalog backends. Exchange the saved files with the existing Ubuntu amd64 release and compare part IDs, joint endpoints, quantities, elevations and recovered source bytes. Record exact OS, CPU, runtime and install results before listing the target as supported.
