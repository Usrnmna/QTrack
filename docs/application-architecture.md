# Application architecture

[Project overview](../README.md) · [Files and data](files-and-data.md) · [Offline implementation](offline-implementation.md)

## Screens and features

| Area | Hosted behavior |
| --- | --- |
| Home | Lists browser-saved plans and opens a selected plan. Supports creating, renaming, deleting, and importing plans, plus access to settings, About, and feedback. |
| New layout | Selects G, O, HO / OO, N, T, or Z and then chooses a manufacturer or track system from the catalog index. The chosen system supplies the initial library and the scale supplies the starting dimensions. |
| Track editor | Adds parts from a categorized list or from a connector, including drag placement. Tools handle selection, movement, rotation, supported flips, deletion, and joining or separating track. The view supports pan and zoom and exposes selectable elements for keyboard navigation. |
| Layout Boundary mode | Edits a polygon by moving corners or edges, inserting or removing corners, or choosing a preset or custom rectangle. |
| Undo and redo | Replays or reverses editing actions in the current editor session. Tool operations can group several changes into one undo step. |
| Shopping List | Counts placed parts by definition and displays the quantity, description, and manufacturer number. The screen reloads the design and its libraries. |
| Settings and help | Includes distance display formats, context-sensitive keyboard help via `?`, and a dedicated keyboard reference. |
| Save and export | Saves the design in the current browser profile. Export writes a `.trackapp` file, which Home can import as a new local design. |

The editor's mode selector includes a disabled Scenery entry. The deployment contains some code for scenery, flex-track definitions, guest handling, and trial behavior. The trial flag was false in the inspected editor, and the downloaded catalogs contained four types of sectional definitions. The presence of other modules does not establish a usable feature. [Application feature overview](https://trackplanner.app/) · [Layout Boundary instructions](https://trackplanner.app/blog/2026-04-04--layout-shape.html) · [Keyboard accessibility update](https://trackplanner.app/blog/2023-12-31--keyboard-access.html) · [Deployment screen and tool bundle](https://trackplanner.app/app/js/main-e4317507.017acedb.js)

## Startup and routes

1. The host serves a small HTML shell at `/app/`. It sets a base path, displays a loading indicator, and references the stylesheet, icons, manifest, and deferred Webpack scripts. The HTML has an empty `#app` mount point. [Application shell](https://trackplanner.app/app/)
2. The entry module loads compatibility polyfills and the application loader. On the window load event, or immediately when the document is already complete, the loader constructs `App` and exposes the instance as `window.trackapp`. [Loader bundle](https://trackplanner.app/app/js/main-33cc77b3.24246a35.js)
3. `App` wires the storage API, screen factory, keyboard help, settings, and Firebase Analytics. It removes the loading indicator and mounts a `backstack-manager` custom element. Navigo resolves the URL and Backstack manages the screen stack. Screens and controls use Lit templates and custom elements. [Application bundle](https://trackplanner.app/app/js/main-d91a9049.85faf6e6.js) · [Router and screen bundle](https://trackplanner.app/app/js/main-e4317507.017acedb.js)

| Path under `/app/` | Screen |
| --- | --- |
| `/` | Home |
| `/new/scale`, `/new/track-:scale` | New layout wizard |
| `/layout/:id/edit?mode=track` | Editor for the local design ID. `boundary` is the other enabled mode. |
| `/layout/:id/shopping-list` | Parts count for the local design ID |
| `/settings`, `/about`, `/help/keyboard` | Settings, About, and keyboard reference |

The router uses browser history and path-based URLs. Direct requests to `/app/new/scale` and `/app/layout/1/edit` received the HTML shell. The ID is resolved inside the current origin's browser storage. A hosted deep link therefore needs both a server-side shell fallback and a local design with that ID. The deployed host also returned HTML for a nonexistent catalog path. [Scale route](https://trackplanner.app/app/new/scale) · [Editor route](https://trackplanner.app/app/layout/1/edit) · [Router implementation](https://trackplanner.app/app/js/main-e4317507.017acedb.js)

## Editor model, input, and rendering

- `Design` owns placed parts, a boundary polygon, connector relationships, a spatial index, and a command history. A `DefinitionCollection` parses catalog entries into reusable geometry. Each placed sectional part supplies an ID and a transform against its definition. Load order matters. The editor resolves libraries before instantiating parts, then reconnects endpoints using the saved connection records. [Design and geometry bundle](https://trackplanner.app/app/js/main-d91a9049.85faf6e6.js)
- `Layout` installs a tool for the current mode and delegates pointer, gesture, and keyboard events to it. A tool can query nearby track and endpoints, transform a preview, and commit model actions. The point tree supports nearest-endpoint queries. The range tree indexes part bounding boxes. Snapping uses screen distance for candidate search and compares world distance and angle when evaluating aligned joints. [Tools bundle](https://trackplanner.app/app/js/main-e4317507.017acedb.js) · [Spatial indexes and view bundle](https://trackplanner.app/app/js/main-d91a9049.85faf6e6.js)
- `track-view` draws the layout on a 2D Canvas inside its shadow DOM, with grid, part outlines and centerlines, and the boundary. It converts between screen, canvas, and world coordinates and schedules dirty redraws with `requestAnimationFrame`. DOM controls and focus targets supply menus and editing handles. Hammer.js handles gestures. [View bundle](https://trackplanner.app/app/js/main-d91a9049.85faf6e6.js)
- `History` records forward and inverse actions for adding, removing, moving, connecting, disconnecting, and changing the boundary. Undo and redo update the live design. The JSON stores the resulting model state. [Design and history bundle](https://trackplanner.app/app/js/main-d91a9049.85faf6e6.js)

## Save and reopen flow

The wizard creates a local design record and navigates to the editor. On open, `Layout` reads the record through `LocalStorageAPI` and supplies the catalog loader to `Design.fromJSON`. After reconstruction it sets the boundary, populates the view, subscribes to design events, and activates the editing tool. [Storage API bundle](https://trackplanner.app/app/js/main-d91a9049.85faf6e6.js) · [Wizard and editor bundle](https://trackplanner.app/app/js/main-e4317507.017acedb.js)

The editor saves when requested and before several menu transitions. It also attempts a save when the page becomes hidden and during unload if there are unsaved changes. Saving serializes the design, updates metadata, and stores a generated PNG thumbnail as a data URL. Export serializes the current in-memory design directly to a downloadable file. The deployed app uses browser storage for these operations. Firebase handles analytics and the examined client has no active cloud design store. [Storage API bundle](https://trackplanner.app/app/js/main-d91a9049.85faf6e6.js) · [Save and file export implementation](https://trackplanner.app/app/js/main-e4317507.017acedb.js) · [Analytics adapter](https://trackplanner.app/app/js/main-33cc77b3.24246a35.js)
