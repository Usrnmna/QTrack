# Phase 3 review — native layout editing and exchange

The editor created a three-part layout on Ubuntu GNOME, saved it to the library, and reopened it in a second process. The exported file reopened through the native file picker and in the hosted planner. The hosted shopping list and the native parts list agreed. Both restricted native processes completed with zero IP socket attempts. [Acceptance record](evidence/phase-3-exchange.json) · [Editor screenshot](images/phase-3-editor.png)

## From inspection to editing

| Action | Code and behavior |
| --- | --- |
| Launch or inspect | [Module entry](../trackplanner/__main__.py) starts the Qt window. [Open](../trackplanner/desktop.py) reads one bounded snapshot. The displayed file stays read-only. [Parser](../trackplanner/importer.py) and [six supported definitions](files-and-data.md#native-compatibility) are shared by inspection and editing. |
| Choose an editable plan | [`MainWindow.new_layout`](../trackplanner/desktop.py) starts an unsaved board. [`MainWindow.copy_inspection`](../trackplanner/desktop.py) imports the exact bytes already inspected and starts editing the copy. Reopen a saved entry and select **Edit → Edit library plan** to change that entry. |
| Place and select | [`EditorPanel`](../trackplanner/editor_panel.py) supplies the catalog and indexed endpoint selectors. [`LayoutCanvas.mousePressEvent`](../trackplanner/canvas.py) maps a click to a placement or hit-tests transformed beds. [`Editor.place`](../trackplanner/editing.py) assigns the new ID and retains existing IDs. User-facing coordinates are meters, and positive angles turn counterclockwise. |
| Move, rotate and join | [`Editor.transform`](../trackplanner/editing.py) carries the connected group rigidly about the selected part. [`Editor.connect`](../trackplanner/editing.py) rotates and translates the moving group to oppose the chosen fixed connector. Joining within one group requires its free endpoints to align already. [`Editor.disconnect`](../trackplanner/editing.py) removes one indexed joint and retains the positions. [`Part.place`](../trackplanner/model.py) transforms rail geometry, connector centers and outward headings together. |
| Boundary and history | [`Editor.set_boundary`](../trackplanner/editing.py) validates the perimeter as one edit. [`Editor._commit`](../trackplanner/editing.py) adds one immutable snapshot per completed operation and discards the redo branch after a new edit. Pointer movement previews the displacement. Releasing the drag commits once. Undo restores poses and joint identities together. Returning to the saved layout clears the title asterisk. |
| Save or leave | [`MainWindow.may_leave`](../trackplanner/desktop.py) handles Save, Discard and Cancel. [`PlanLibrary.save`](../trackplanner/library.py) validates and writes the working revision and count in one SQLite transaction. An existing revision must still match the editor's saved baseline. A failed commit retains the previous revision and the in-memory edits. |
| Backup and export | [`PlanLibrary.original`](../trackplanner/library.py) retrieves the original import bytes or the first save of a native layout. **File → Recover original to file…** writes them to a separate destination. [`PlanLibrary.protect_destination`](../trackplanner/library.py) guards the database and recorded sources. Phase 2 rows had no source path, so the guard also recognizes their original bytes. [`serialize`](../trackplanner/editing.py) emits v3 records after checking joint alignment. [`write_atomic`](../trackplanner/editing.py) flushes a sibling temporary file before replacing a destination. Export keeps the library's save point. |
| Count and paint | [`quantities`](../trackplanner/editing.py) counts full definition IDs. [`MainWindow._counts`](../trackplanner/desktop.py) updates the visible rows, total and status bar. [`LayoutCanvas.paintEvent`](../trackplanner/canvas.py) projects boundary, rails, selected connector indices and joint markers using the same camera. |

## Desktop acceptance

The fixture was created through the production Qt controls in a fresh XDG data directory. The five ordered board vertices in meters were (−0.25, −0.15), (0.25, −0.15), (0.25, 0.08), (0.18, 0.15) and (−0.25, 0.15). Both native processes and the hosted return matched them exactly. The independent geometry oracle uses the crossing's 44.9 mm half-span along each axis and the straight's 31 mm half-length. [`expected`](../tools/gnome/exercise_editor.py) · [Expected and observed values](evidence/phase-3-exchange.json)

| Part ID | Definition | Center in meters, rounded | Rotation |
| ---: | --- | --- | ---: |
| 1 | `n-atlas-c80.X-90` | (0.025, 0.015) | 30° |
| 2 | `n-kato-unitrack.S-62` | (0.049457931028, 0.106278241245) | 75° |
| 3 | `n-kato-unitrack.S-62` | (−0.13, 0.065) | 340° |

The saved joint connected **part 2, connector 1** to **part 1, connector 3** at (0.041434540630, 0.076334540630) m. Both endpoints, all other connector positions and the three centers matched within 10⁻¹² m. Rotations matched within 10⁻¹⁰ degrees. The editor permits a joint gap up to 10⁻⁷ m and a tangent error up to 10⁻⁶ degrees when writing a plan. Imported plans with misaligned joints can be inspected and repaired. [`assert_layout`](../tools/gnome/exercise_editor.py) · [Command tests](../tests/test_editing.py)

| Acceptance check | Observation |
| --- | --- |
| Edit and undo | Placed the three tracks, changed the polygon, joined the straight to crossing connector 3, disconnected, undid and redid. One undo reversed a multi-event drag of the connected pair. Rotation carried both tracks. Undo back to the saved pose cleared the dirty indicator. |
| Painting | Both launches checked both rails at three positions along each route, the joint marker, and fitted boundary corners against independently projected points. Each checked initial fit, compositor resize, pan, zoom and final fit. The edit canvas resized from 336 × 601 to 2216 × 1420 logical pixels. The restart canvas resized from 336 × 601 to 1256 × 912. |
| Restart | A separate process found exactly two library entries. The crossing design matched the saved board, all poses, endpoints and quantities. The mixed fixture retained its committed 28° turnout angle after a subsequent 37° change was discarded. Opening the exported crossing through the picker returned to inspection. |
| Save and navigation failures | Cancel on close retained the dirty layout. A second SQLite connection held a shared read lock. Choosing Save on close failed at commit, left the window open and preserved both the previous revision and pending edits. Retrying after releasing the lock succeeded. An attempted second join on an occupied connector left the saved layout intact. |
| Export failures and source integrity | Cancel preserved pre-existing destination bytes. A confirmed overwrite inside a read-only directory failed and preserved the same bytes. Retrying Save As to a writable location succeeded. Editing the public nine-part mixed fixture through an explicit local copy left its source and recovered backup byte-identical after save and restart. All three SHA-256 values were `a8ec977fc790dd23454184b25eaf82e421687cf463f93a26af086d0dd1fb1f77`. |

[`edit`](../tools/gnome/exercise_editor.py) exercises the controls and failures. [`navigate`](../tools/gnome/exercise_editor.py) checks the pixels. [`EditingTests.test_backup_conflict_and_failed_export`](../tests/test_editing.py) also injects a failed final replace and a stale second-writer save. [`DesktopTests.test_editable_snapshot_is_protected_after_restart`](../tests/test_desktop.py) checks an external source change between Open and Create editable local copy.

## Hosted exchange

The online check used Chromium 159.0.8154.6 and Playwright 1.65.1 in a fresh browser context. The driver verifies the disposable native file's SHA-256 before opening the hosted site. The file selected through **Import from File** had SHA-256 `da361396ac3203c5ea3d8ff8d9ee960e42b2b7acb4d8dcb7e7e31eb40e392477`. The live scene exposed both expected joint coordinates. The shopping list showed **2 × Kato 20-040** and **1 × Atlas 2569**, total **3**. The hosted **Export to File** returned SHA-256 `a367fac465a23d347143aab4297badfb71e60ceafbd47e60100115f6ddb363f2`. Its joint record was `[1,3,2,1]`, the same undirected connection as the native `[2,1,1,3]`. The native parser also read the returned bytes and reproduced the same parts, boundary, libraries and endpoint pairs. Hosted export compatibility was demonstrated for this crossing and straight layout. [Online driver](../tools/hosted/roundtrip.cjs) · [Returned records, scene endpoints and shopping rows](evidence/phase-3-exchange.json)

## Runtime and reproduction

Ubuntu 26.04.1 LTS, GNOME Shell 50.1, Wayland session, Qt `wayland` backend, Python 3.14.4, Qt/PySide6 Essentials/shiboken6 6.12.0, SQLite 3.46.1, systemd 259.9 and strace 6.19. The edit process reported DP-1 with a window scale of 1⅓ and a screen device-pixel ratio of 2. The restart process reported HDMI-1 at 100%. The packaged catalog revision was `n-sectional-2`, SHA-256 `e7053a2f00c2d9fcbe514c1c186a22ea8cbd931a486ff66d557ec604cfa1adcc`. [Catalog](../trackplanner/catalog.json) · [Runtime measurements](evidence/phase-3-exchange.json)

| Native process | Traced tasks | Unix socket or socketpair calls | Netlink | IP attempts | Listeners, custom peers, browser processes or mappings |
| --- | ---: | ---: | ---: | ---: | ---: |
| Edit, failures, saves, export and recovery | 1,404 | 49 | 2 | 0 | 0 |
| Restart, reopen and compare | 1,399 | 42 | 2 | 0 | 0 |

The restriction control verified denial of IPv4 and IPv6 stream and datagram socket creation, including any possible loopback destination. Ordinary Unix IPC included Wayland, D-Bus, accessibility, GVfs and system account lookup. The traces also recorded the bubblewrap probe and the system SVG loader. Each audit inspected the entire descendant trace through exit and 120 distinct executable mappings. The online browser ran separately. Raw traces, per-process audits, screenshots and source copies are under `.verification/run-UQu1Db8v/`. The portable evidence includes hashes of both traces and audits. [Restriction launcher](../tools/gnome/verify.sh) · [`audit`](../tools/gnome/audit_trace.py) · [Evidence](evidence/phase-3-exchange.json)

Run these commands from the repository root.

```sh
.venv/bin/python -m trackplanner
QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests -v
bash tools/gnome/verify.sh phase3
```

The launcher runs each mode under the following filter and tracer. It supplies the fresh XDG data, configuration and cache paths and preserves the current GNOME session environment. The logged-in account's other processes retain their network access.

```sh
systemd-run --user --wait --pipe --collect --working-directory="$ROOT" \
  -p 'RestrictAddressFamilies=AF_UNIX AF_NETLINK' -p NoNewPrivileges=yes \
  -p SystemCallArchitectures=native -p 'SystemCallFilter=~io_uring_setup' \
  --setenv="PYTHONPATH=$ROOT" --setenv="XDG_DATA_HOME=$OUT/data" \
  --setenv="XDG_CACHE_HOME=$OUT/cache" --setenv="XDG_CONFIG_HOME=$OUT/config" \
  strace -f -yy -s 160 -o "$OUT/$MODE/trace.log" "$ROOT/.venv/bin/python" \
  tools/gnome/exercise_editor.py "$OUT/$MODE" "$MODE"
"$ROOT/.venv/bin/python" tools/gnome/audit_trace.py "$OUT/$MODE/trace.log"
```

To repeat the separate hosted check, set `OUT` to the Phase 3 run directory, `NODE_PATH` to the directory containing Playwright, and `CHROMIUM_PATH` to the test Chromium executable. These are verification dependencies only.

```sh
node tools/hosted/roundtrip.cjs "$OUT/edit/crossing-exchange.trackapp" "$OUT/hosted.json"
```

Before changes, all 12 Phase 2 regression tests and both live library launches passed. The finished application passed all 21 regression tests, including portable editing and storage, Qt, trace auditing and review bookmarks. The six portable editing tests also passed with Python site packages disabled. Documentation validation resolved 164 repository-relative links and 77 named Python bookmarks. The previous GNOME workflows passed (`bash tools/gnome/verify.sh phase1` and `bash tools/gnome/verify.sh phase2`). The original Open run is under `.verification/run-CHReKArK/`, and the final library regression is under `.verification/run-HzhK8Vnc/`. Both previous workflows retained zero IP attempts. Testing covers Ubuntu GNOME, the six packaged definitions and the stated exchange fixture. Installers, upgrades, additional catalogs and platform ports remain outside this phase. [Phase checklist](superpowers/plans/2026-11-27-offline-trackplanner.md)
