# Native offline TrackPlanner implementation plan

[Project overview](../../../README.md) · [Hosted application architecture](../../application-architecture.md) · [Files and plan format](../../files-and-data.md) · [Offline implementation guide](../../offline-implementation.md)

The first deliverable is a native desktop viewer that opens an existing version 3 `.trackapp` file and renders its boundary, track geometry, and saved joints. Launch the viewer directly as a local program. Use Python 3 with PySide6 and Qt 6 Widgets for the native window and drawing surface. The layout model runs in-process and the catalogs load from disk. The application has no browser engine, webview, HTTP server, localhost port, or application-managed socket dependency. Ubuntu GNOME is the verified first target. Phase 4 supplies a versioned offline zipapp for Ubuntu amd64.

For a normal Ubuntu desktop session, the socket constraint covers the application's own services and data paths. The display session can use OS-managed local IPC, such as the Wayland display socket. Verification must distinguish those connections from any application service and check for attempted or successful IP networking, including loopback. [Wayland protocol](https://wayland.freedesktop.org/docs/book/Protocol.html) · [D-Bus transports](https://dbus.freedesktop.org/doc/dbus-specification.html#transports)

## Qt framework

Use PySide6 directly as the single supported Python binding. QtPy provides a common import interface for projects that support multiple Qt bindings and still needs an installed binding. Keep the Phase 1 geometry, catalog, and file parsing modules in plain Python, with Qt imports confined to the desktop and drawing code. During implementation, pin the Python and PySide6 versions tested on the target Ubuntu system. [Qt for Python](https://doc.qt.io/qtforpython-6/) · [QtPy project documentation](https://github.com/spyder-ide/qtpy#readme)

| Qt component | Responsibility |
| --- | --- |
| `QApplication` and `QMainWindow` | Own the event loop and main window. Provide an Open action, layout view, and import status. |
| `QFileDialog` | Select a local `.trackapp` file and return its path to the importer. Add Save As in Phase 3. |
| Custom `QWidget` with `QPainter` | Paint the boundary, track shapes, and joint markers. Use one world-to-view transform for fit-to-view, pan, and zoom. Keep the transform and paint code independent of the file dialog. |

[Main window](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QMainWindow.html) · [File dialog](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QFileDialog.html) · [Painting API](https://doc.qt.io/qtforpython-6/PySide6/QtGui/QPainter.html)

## Portability for later releases

Keep Ubuntu GNOME as the first implementation and verification target. The shared parser, layout model, geometry, catalogs, and their tests should be portable Python. Use Qt's standard dialogs, shortcuts, and logical coordinates. Use Python path and packaged-resource APIs so the application can find its data independently of the working directory and host path conventions. When persistence is added in Phase 2, obtain the application data directory at the desktop boundary through Qt's standard paths API and pass that directory to the storage code. [Qt standard paths](https://doc.qt.io/qtforpython-6/PySide6/QtCore/QStandardPaths.html) · [Qt platform support](https://doc.qt.io/qt-6/supported-platforms.html)

Keep GNOME verification, Linux network isolation and tracing, runtime dependency lists, and launchers in platform-specific test or packaging tooling. Reuse the same format and geometry fixtures on later targets. Other Linux distributions, macOS, and Windows can each receive their own launcher, dependency and package configuration, and offline verification procedure when a port is authorized. Application compatibility on those targets remains unverified.

## Source and catalog paths

| Path | Approach | Required inputs |
| --- | --- | --- |
| Independent native implementation | Implement the documented file contract, compatible geometry, and a native viewer with original controls and assets. Start with the planning subset that opens, resolves, and renders an existing export. | A real export available for testing and permitted geometry with compatible part IDs and connector ordering. |
| Native port using authorized original source | Inspect the publisher's checkout for portable parsing, catalog, and geometry logic. Reuse portable modules in-process where practical, or adapt the relevant logic to the native implementation. Port browser-specific file selection and Canvas/DOM rendering to Qt Widgets, and use direct filesystem access for catalogs and plan storage. A small port can start with the importer, geometry, and view. | Publisher permission covering the intended reuse, a source checkout, and permission for any reused catalog and assets. |

The independent route is the planning baseline. Upstream access and reuse permission remain unconfirmed. Catalog coverage determines which exports can open under either route. A `.trackapp` file contains IDs and placement records, so the native program must have compatible local definitions before it can draw the plan. [Deployed HTML](https://trackplanner.app/app/) · [Catalog and file contract](../../files-and-data.md#track-catalogs)

## Implementation boundaries

| Area | Responsibilities |
| --- | --- |
| Plan importer | Read selected file bytes, parse UTF-8 JSON, validate version 3, resolve catalog references, and return a complete layout or an actionable error. Keep file dialogs and storage outside the importer. |
| Catalog loader | Load versioned definitions from packaged files. Resolve library and part IDs to geometry and ordered connectors. Resolve definitions from the installed read-only SQLite database with the full JSON catalog as fallback. |
| Layout and renderer | Hold the boundary polygon, placed parts, and saved joints. Convert meter coordinates and exported degrees to the drawing space. Render into the native drawing widget and provide fit-to-view, pan, and zoom. |
| Desktop application | Own the window, Open dialog, error display, and application lifecycle. Add local plan management after the viewer works. |
| Tests and fixtures | Record the fixture provenance and expected parts, transforms, boundary, and joints. Verify parser behavior, drawing geometry, native file opening, and the socket boundary. |

## Phase 1 — Open a real plan in a Qt Widgets window

Verified on the existing Ubuntu GNOME Wayland desktop with the hosted Atlas straight pair. [Implementation walkthrough and acceptance evidence](../../phase-1-review.md)

- [x] **Select the reference export.** Use an existing real version 3 `.trackapp` file. If needed, export a disposable layout from the hosted planner before the offline test. Use a fixture with a rotated part and a saved joint, or add a second real export that supplies those features. Record the expected boundary vertices, part count, representative transform, joint count, and endpoint IDs and indices. Keep private plans outside version control.
- [x] **Prepare the smallest compatible catalog.** Inventory the referenced library and definition IDs. Package the permitted geometry needed by the chosen files. Verify dimensions and connector order. Use a synthetic fixture for early parser checks if needed. Close the phase using the real export.
- [x] **Build the Qt viewer.** Provide a documented local launch command, such as `python -m trackplanner` once the package is installed. Wire the Open action in `QMainWindow` to `QFileDialog` and display the validated layout in the `QPainter` drawing widget. Read the file and its definitions directly from disk. Check file size and UTF-8 JSON, then validate the boundary, part IDs, finite transforms, and connector references before switching views. Preserve meter coordinates and rotation, draw the tracks and boundary, show saved joints, and provide fit-to-view, pan, and zoom. An invalid file or missing definition leaves the current plan visible and identifies the problem.
- [x] **Verify the view against the fixture.** From a fresh application data directory, open the reference export through the native dialog. Compare the displayed boundary and track placement, including a rotated part, against the expected geometry. Verify the part count and joint count, and use the layout model to check the identities of both endpoints of a saved joint. Verify that resizing, fitting, panning, and zooming keep visible joint markers aligned with their track endpoints. Test malformed JSON, unsupported versions, unresolved libraries and parts, and invalid connector indices. Check that opening the file leaves the source export unchanged.
- [x] **Verify the runtime boundary on the existing Ubuntu GNOME desktop.** Run the app directly in the current desktop session. Use a restriction scoped to the app and its children that blocks IPv4 and IPv6, including loopback, while allowing normal desktop IPC. Use the current GNOME session and record its session type, Qt platform backend, display scale, and file dialog behavior. Trace the app and its children from launch through close. Require zero attempted or successful IP socket use (`AF_INET` and `AF_INET6`), zero application listeners or custom socket peers, and a runtime free of browser engines and webviews. Record normal desktop IPC separately. [Qt platform integration](https://doc.qt.io/qt-6/qpa.html) · [Qt display scaling](https://doc.qt.io/qt-6/highdpi.html) · [Desktop file chooser portal](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.FileChooser.html)
- [x] **Provide manual review bookmarks.** Add docstrings and comments that explain the contracts and non-obvious behavior. Update affected docs to match the implementation and test results. Add a linked code walkthrough from application entry and file selection through import validation, catalog resolution, geometry, painting, and offline verification. Identify the files and symbols reviewers should inspect and verify that each bookmark resolves.

**Exit criterion.** The native executable opens and renders a real hosted export with packaged data on its first run on the Ubuntu GNOME desktop. The verification records the fixture version, catalog revision, expected and observed geometry and joints, and zero TCP or UDP socket use. The viewer opens plans in memory, and the handoff includes the verified code walkthrough.

## Phase 2 — Local plan storage and broader compatibility

Verified with two independent GNOME launches and the mixed Atlas/Kato fixture. [Walkthrough and evidence](../../phase-2-review.md)

- [x] Add a local plan library with listing, renaming, reopening, and parts counts. Store validated files and metadata under a stable application data directory. Use atomic writes so a failed update leaves the previous save usable.
- [x] Expand to representative version 3 files using straight, curved, turnout, and complex geometry as compatible catalogs become available. Include a nonrectangular boundary, connected track, and mixed libraries where supported.
- [x] Publish the supported file versions, catalog IDs, catalog revisions, and tested geometry. Add earlier format versions only after representative exports are available.
- [x] Verify import, persistence, and reopen after process restart. Check that failed imports leave no partial plan or metadata. Repeat the Phase 1 runtime checks through these workflows.

**Exit criterion.** A validated import reopens after restart with the same boundary, transforms, joints, and parts count. Plans remain available after a failed import or save.

## Phase 3 — Edit, save, and exchange plans

Verified in two restricted GNOME processes and a separate hosted session for the three-part crossing layout. [Editor walkthrough and evidence](../../phase-3-review.md)

- [x] Add plan creation, part selection and placement, move and rotate, connection and disconnection, and polygon editing. Add grouped undo and redo as editing operations are introduced.
- [x] Add explicit save, unsaved-change feedback, and a native Save As dialog. Preserve the original import as a backup. Claim hosted file compatibility only after a hosted round trip verifies the exported plan's geometry, joints, and boundary.
- [x] Run the edit, undo, save, restart, reopen, and export flow offline. Verify the Save As dialog on the Ubuntu GNOME desktop, shopping-list counts, and failure recovery.

**Exit criterion.** A user can create, edit, save, reopen, and export a supported plan in the native program while offline.

## Phase 4 — Package, install, and upgrade

Implemented for Ubuntu 26.04 amd64 GNOME Wayland. Desktop-entry activation was exercised by ID through GTK/GIO. [Installation, backup and evidence](../../phase-4-review.md)

- [x] Package the native application, its pinned Python and PySide6 runtime, the Qt platform plugin and system libraries needed by the supported desktop session, and versioned catalogs. Document offline installation dependencies, the desktop launcher, backup, and restore. Verify that the application starts with no runtime downloads. [Qt for Python deployment](https://doc.qt.io/qtforpython-6/deployment/index.html)
- [x] Test installation and first launch from the GNOME application launcher using offline-available dependencies. Verify the Qt platform plugin for the supported session type. Open the Phase 1 reference file, save and reopen an edited plan, and trace the installed application for the same runtime boundary.
- [x] Verify that upgrading preserves user plans, settings, and definitions needed by supported files. Publish the tested OS, dependencies, supported formats, and catalogs for each release.

**Exit criterion.** Users can install, launch, open, edit, back up, and upgrade the native program with networking unavailable.

## Optional future catalog databases

Phase 4 implements the embedded SQLite option. The read-only image supplies the six definitions in revision `n-sectional-2` in-process. The packaged JSON file resolves the complete supported set when SQLite is explicitly disabled or its image is missing, stale, corrupt, incomplete or incompatible. Both modes share geometry construction and the writable plan library. Installed edit, save and restart checks cover both backends. An external database or catalog service remains a separately approved future integration. [Catalog review and evidence](../../phase-4-review.md) · [SQLite direct file access](https://sqlite.org/serverless.html)

## Scale-first catalog browser

The 0.5.0 catalog adds OO and O to N, with 17 selectable definitions. The browser groups related tracks by function and product family. Rails supply the part symbols, and a selected layout connector restricts the choices by scale, gauge, rail count and occupancy. Positions and catalog dimensions can be displayed in metric or imperial units. [Catalog and units guide](../../../README.md#browse-track-and-choose-units) · [Installed acceptance](../../evidence/catalog-browser.json)

## Future catalog research

- [x] Investigate PIKO G-scale track and publish the verified sectional set. Revision `sectional-4` includes 22 straights, curves, handed turnouts, crossing and rerailer sections in five categories. Both catalog backends passed the installed connector check. [Product numbers, dimensions, connector order and trace evidence](../../piko-g-track.md)
- [x] Resolve nominal R5 geometry for 35216 and 35222–35225 against dated PIKO drawings and independent endpoint records. Lot-specific measurement remains open. [Production-year evidence](../../piko-g-track.md#r5-evidence-across-production-years)
- [x] Compare LGB brass G track and the four O-gauge systems, display O designation and center radius, and isolate rail-count and power profiles in menus and joints. [Coverage and remaining part qualifications](../../sectional-track-crosscheck.md)

## Proposed elevation and structural planning

The following design is implemented in 0.8.0. Select a connected route, set two board-relative railhead elevations, and inspect the side profile alongside the plan. The native library and .trackplan format preserve elevations. Hosted v3 exchange remains two-dimensional. [Workflow and installed evidence](../../elevation-workshop.md)

| Planning element | Proposed behavior |
| --- | --- |
| Grade and direction | Compute signed percent grade as 100 × change in railhead height / horizontal centerline run. Use arc length through curves and the chosen route through switches. A 60 mm rise over 3 m is +2%. Traversing the same route in reverse gives −2%. A 2 in rise over 100 in gives the same result. Flag a zero run. Show grade transitions so a user can reserve length for a vertical easement. |
| Risers and piers | Give each support a location along the route, base elevation, fixed height or adjustment range, and contact surface. Account for roadbed thickness between support top and railhead. Report required support heights and any outside the selected product's range. |
| Platforms | Distinguish a baseboard or elevated deck that carries track from a station platform beside the rails. Record top elevation, outline and thickness. A station platform can constrain side clearance without joining the rail network. |
| Bridges | Record span, deck top, underside and pier positions. A bridge with built-in rails exposes its qualified rail ends. A structural span accepts a separate track section and contributes no electrical joint. |
| Crossings and clearance | A plan-view overlap alone creates no joint. At an overpass compare bridge underside with the lower railhead and required vehicle envelope. Unknown deck depth or vehicle height gives an unknown clearance result. Show both routes and the measurement in profile. |
| Interaction | Keep scale and circuit first for track. Browse structural supports by compatible dimensions and attachment surface. Allow fixed heights on level platforms and gradients on approach routes. Use the current metric/imperial control and optional plan grid. |

Proposed acceptance cases include a level passing loop, uphill and downhill approaches, a constant grade around a known-radius curve, a grade change near a turnout, an impossible fixed-height loop, and an overpass with adequate, insufficient and unknown clearance. Track connectivity must continue to enforce rail count, supply and joiner. Stock-specific grades and clearances require user or product inputs. Native save/reopen and explicit flat export are covered by the installed check. Physical running tests, continuous vertical easement geometry and 3D rendering are outside this implementation.
