# Offline implementation guide

[Project overview](../README.md) · [Application architecture](application-architecture.md) · [Files and data](files-and-data.md)

## What offline use needs to provide

The native application needs its executable, runtime dependencies, and compatible track definitions available locally. A PySide6 Qt Widgets window opens files directly from disk. The layout model, renderer, and catalog loader run in the application process. A `.trackapp` export references track definitions by ID, so each supported layout needs matching local geometry and connector ordering. [Catalog and plan format](files-and-data.md)

The deployed HTML carries a Centauri Digital notice requiring express written permission for copying or distributing TrackPlanner.app. Reusing modules from the original application depends on a source checkout and the relevant permissions. The independent implementation is the current planning baseline. It uses original native controls and permitted catalog data. [Deployed HTML](https://trackplanner.app/app/)

## Hosted tests and findings

Tests used Chromium 159.0.8154.6 and disposable browser contexts on November 27, 2026. Playwright blocked or disconnected requests as described below. The test layout was a disposable N-scale Atlas Code 80 design. [Hosted app](https://trackplanner.app/app/) · [Catalog index](https://trackplanner.app/app/track-libraries/_index.json) · [Atlas Code 80 catalog](https://trackplanner.app/app/track-libraries/n-atlas-c80)

| Condition | Observed result |
| --- | --- |
| Normal online startup | The app rendered Home and requested Montserrat from Google Fonts. Firebase and Google Tag Manager requests were also observed. |
| Hosted origin available, third-party requests blocked | Created the N-scale plan, placed a straight, ran undo and redo, and opened the Shopping List with quantity 1 for Atlas 2501. Export produced version 3 JSON. Import opened a new design with the same part. |
| Existing editor disconnected after opening the imported plan, with HTTP caching disabled by request interception | Switched to Layout Boundary mode and saved locally. The stored version 3 plan contained the existing part. Opening the Shopping List attempted a new catalog fetch and failed to populate its rows. |
| Previously loaded Home, normal HTTP cache enabled, then disconnected | Reload showed Home from the warmed browser. Entering the new-layout wizard required a first request for the catalog index, which failed and left Create disabled. |
| Fresh browser context with networking disabled before launch | Navigation to the hosted app failed with `ERR_INTERNET_DISCONNECTED`. |

No service-worker registration, controller, or Cache Storage entries were present in the tested hosted contexts. The web manifest contains standalone launch metadata. The warm reload is evidence that an ordinary HTTP cache can help, while a fresh launch and first catalog access still need a reachable source. [Hosted manifest](https://trackplanner.app/app/manifest.902b97a80ba2046752e58ea3715211a1.json) · [Installability guide](https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Guides/Making_PWAs_installable) · [Service worker caching](https://developer.mozilla.org/en-US/docs/Web/API/Service_Worker_API/Using_Service_Workers)

## Native runtime

```mermaid
flowchart LR
    Input["Plan file on disk"] --> Importer["In-process importer"]
    Catalogs["Installed read-only SQLite catalog"] --> Importer
    Fallback["Packaged JSON fallback"] --> Importer
    Importer --> Model["Validated layout model"]
    Model --> Window["Qt Widgets window and drawing widget"]
    Importer -->|Validated bytes and metadata| Library["Local SQLite plan library"]
    Library -->|Reopen working revision or original| Importer
    Window -->|Placement, snap, pose, boundary| Editor["Portable editor and undo history"]
    Editor -->|Working layout| Window
    Editor -->|Explicit save| Library
    Editor -->|Atomic export| Export["Local version 3 file"]
```

| Component | Offline design |
| --- | --- |
| Native desktop program | Launch the executable directly. Use `QMainWindow` for the window, `QFileDialog` for selecting local files, and `QPainter` in a custom `QWidget` for the layout view. The program loads its resources from disk without a browser engine, webview, web server, or network service. |
| Catalog loader | Read the versioned SQLite image or packaged JSON in-process. Resolve all advertised layouts using the local definitions. Report missing or incompatible data with the relevant IDs. |
| Design and tools | Draw the boundary and supported sectional tracks, apply transforms, and show saved joints. The editor uses immutable layout snapshots for placement, group transforms, endpoint snapping, boundary changes and undo. The same snapshot supplies painting and parts counts. |
| Local persistence | Open uses memory only. Import stores exact validated bytes, name and count in a single transaction under Qt AppDataLocation. Rename updates one row by ID. Explicit Save commits a working revision and count while preserving the original bytes. Reopen validates the current revision. |
| Interoperability | Validate the file size, JSON shape, version, part IDs, coordinates, boundary, and connector references before display or storage. Preserve the original input file. |
| Ubuntu installation | A local versioned zipapp installs an isolated Python/Qt runtime and a GNOME desktop entry. An atomic release switch preserves the writable plan library and Qt settings. [Package and recovery procedures](phase-4-review.md) |

The core workflow uses disk and in-process calls. Run the Phase 1 test directly on the existing Ubuntu GNOME desktop. Scope the IPv4 and IPv6 restriction to the app and its children, including loopback, and retain normal desktop IPC such as the compositor's local Unix socket. Trace attempted and successful socket operations. Record the session type, Qt platform backend, display scale, and local file dialog behavior. [Wayland protocol](https://wayland.freedesktop.org/docs/book/Protocol.html) · [D-Bus transports](https://dbus.freedesktop.org/doc/dbus-specification.html#transports)

## Portability

Qt Widgets and the shared Python planning core provide a path to other Linux distributions, macOS, and Windows. Keep path handling and resource loading portable. Keep GNOME integration, packaging, and network verification in platform-specific tooling. Ubuntu GNOME is the current verification target. Later ports can reuse the same plan fixtures and geometry tests and supply their own desktop and offline checks. [Qt platform support](https://doc.qt.io/qt-6/supported-platforms.html)

## Development sequence

Phase 1 delivered a native viewer for the version 3 Atlas straight-pair fixture on the Ubuntu GNOME desktop. The code walkthrough follows an Open request from file selection to painting and records the desktop acceptance run. [Phase 1 review](phase-1-review.md) Phase 2 added the local plan library and broader sectional geometry. [Library walkthrough](phase-2-review.md) Phase 3 added editing, explicit save, backup recovery and version 3 exchange. [Editor walkthrough](phase-3-review.md) Phase 4 delivered the Ubuntu offline package, upgrade path and embedded SQLite catalog with full JSON fallback. [Installed lifecycle](phase-4-review.md)

The 0.7.0 catalog includes 27 PIKO sections and 22 LGB sections sharing a qualified Code 332 profile. A circuit selector distinguishes rail count and traction supply before track is offered for placement. Both backends reopen a mixed G joint. [PIKO geometry](piko-g-track.md) · [O-gauge and LGB evidence](sectional-track-crosscheck.md) · [Qt and authoring guide](qt-and-catalog-review.md) [Catalog research checklist](superpowers/plans/2026-11-27-offline-trackplanner.md#future-catalog-research)

## Move existing layouts

1. Open each plan in the hosted editor, select **Menu → Export to File**, and retain the original `.trackapp` files. Save any relevant settings separately. [Publisher's export instructions](https://trackplanner.app/blog/2026-10-04--export.html)
2. Confirm that the local edition ships the libraries listed in each export and can resolve each part definition and its connector indices. If a reference is missing, preserve the source export and report the missing IDs.
3. Import the files through the local edition's file picker. Compare the boundary, part count, placement and joints against the hosted version. In the current application, open **View → Parts list** to compare quantities.

## Acceptance checks

| Check | Expected result in the native edition |
| --- | --- |
| First launch offline | The program starts directly in the Ubuntu GNOME session with a fresh application data directory and app-scoped IPv4 and IPv6 blocking, including loopback. The trace shows zero attempted or successful TCP or UDP socket use and no app-managed socket endpoint. |
| Open a real plan | The file opens through the Qt dialog and shows its boundary, track geometry, rotations, and saved joints. Rendering stays aligned when the view fits, pans, zooms, or resizes at the GNOME session scale. The original file stays intact. |
| First use of each supported catalog | A plan referencing that catalog opens from local assets on first use. Missing or unsupported catalog definitions produce actionable errors. |
| Persistence and editing | From Phase 2, plans reopen after restart. From Phase 3, editing, undo and redo, saving, reopening, and export work while offline. |
| Invalid data and failed saves | A malformed file, unsupported version, unresolved part, invalid connector, or storage error produces a visible error. The previous view or saved design remains available. |
| Package update | Existing plans and settings persist across an upgrade. Previously supported definitions remain available with compatible IDs and geometry. |

Phase 1 passed the native launch, local catalog, geometry, invalid-import and socket checks for the Atlas straight pair on Ubuntu GNOME. Phase 2 verified persistence, update failure recovery, and two IP-restricted launches. [Phase 2 results](phase-2-review.md) Phase 3 verified editing, atomic save and export, failure recovery, and a hosted crossing-layout round trip. [Phase 3 evidence](phase-3-review.md) Phase 4 verified the packaged editor, offline upgrades and restoration on the same Ubuntu GNOME target. [Installed evidence](evidence/phase-4-lifecycle.json) The desktop evidence includes the fixture hash, transformed endpoints, Qt backend and scale, scoped service properties and trace results. [Phase 1 review and reproduction instructions](phase-1-review.md)

Version 0.8.0 adds a native elevation workshop and two views of the local catalog. The catalog list and type grid use the same definitions and compatibility checks. Riser, platform and bridge calculations run in the desktop process. The installed verification upgrades a fresh profile, removes its disposable 2D input and reopens the saved vertical design with the alternate catalog backend. [Elevation workflow and verification](elevation-workshop.md)
