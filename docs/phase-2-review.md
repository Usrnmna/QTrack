# Phase 2 review — local plan library

Two viewer processes on the existing Ubuntu GNOME desktop verified a complete import, rename and reopen. Both library entries survived removal of the disposable source paths, seven invalid imports and two failed database commits. The reopened mixed layout matched the hosted export and the independent hosted geometry measurements. Both launch-to-exit traces recorded zero IP socket attempts. [Rendering and trace evidence](evidence/phase-2-gnome.json) · [Reopened window](images/phase-2-library.png)

## Code walkthrough

| Action | Implementation and verification |
| --- | --- |
| Launch | [Module entry](../trackplanner/__main__.py) calls [`main`](../trackplanner/desktop.py). [`MainWindow`](../trackplanner/desktop.py) obtains Qt’s AppDataLocation and passes the path to [`PlanLibrary`](../trackplanner/library.py). [`PlanLibrary.entries`](../trackplanner/library.py) loads IDs, names and counts for the dock. An empty first launch creates no library file. |
| Inspect or import | [`MainWindow.choose_file`](../trackplanner/desktop.py) and [`MainWindow.choose_import`](../trackplanner/desktop.py) use the same local Qt file dialog. Open displays a resolved in-memory layout. [`PlanLibrary.import_file`](../trackplanner/library.py) passes the one bounded snapshot from [`read_export`](../trackplanner/importer.py) to [`parse_plan`](../trackplanner/importer.py), then stores those exact bytes, the filename stem and the validated count in one row. |
| Resolve and paint | [`load_catalog`](../trackplanner/catalog.py) constructs ordered connectors, trackbed polygons and rail paths from the [packaged dimensions](../trackplanner/catalog.json). [`Part.place`](../trackplanner/model.py) rotates and translates them together. [`_joints`](../trackplanner/importer.py) resolves both saved endpoints. [`LayoutCanvas.paintEvent`](../trackplanner/canvas.py) paints the boundary and paths and projects the marker centers with the same camera. |
| Rename and reopen | [`PlanLibrary.rename`](../trackplanner/library.py) addresses a row by ID. Duplicate display names are allowed. [`MainWindow.choose_name`](../trackplanner/desktop.py) publishes a successful rename without refitting the view. [`PlanLibrary.reopen`](../trackplanner/library.py) validates the stored bytes against the installed catalog and checks the count before [`MainWindow.reopen_selected`](../trackplanner/desktop.py) displays them. |
| Handle failures | [`PlanLibrary._transaction`](../trackplanner/library.py) commits or rolls back and closes the connection before returning. [`MainWindow.import_file`](../trackplanner/desktop.py) reports file and storage errors in the status bar. [`LibraryTests.test_failed_updates`](../tests/test_library.py) forces SQLite commit failures. [`DesktopTests.test_library_selection_survives_failed_import`](../tests/test_desktop.py) checks the selected entry, camera and title. |
| Verify on desktop | [GNOME launcher](../tools/gnome/verify.sh) runs the [restriction control](../tools/gnome/check_filter.py) and two traced launches. [`exercise`](../tools/gnome/exercise_library.py) drives actual picker, rename and reopen controls. [`compare_model`](../tools/gnome/exercise_library.py) and [`check_frame`](../tools/gnome/exercise_library.py) compare the layout and its rendered pixels. [`audit`](../tools/gnome/audit_trace.py) inspects descendants, decoded socket descriptors, local peers, executions and executable mappings. |

## Acceptance results

| Check | Observed result |
| --- | --- |
| Fresh library and source integrity | A fresh XDG data directory contained no entries. The Qt picker imported the two disposable files. Both source copies remained byte-identical to their fixtures. The portable storage test also compared the stored BLOB to the original bytes. [Restart and byte integrity test](../tests/test_library.py) |
| Rename and restart | The first viewer renamed the mixed entry to **Atlas and Kato junction** and exited. The launcher moved both picker inputs out of their original paths. A new viewer PID using the same data directory listed exactly **atlas-pair** (2 parts) and **Atlas and Kato junction** (9). Reopen succeeded for both. |
| Boundary and transforms | All five mixed boundary vertices matched in order: (−0.38, −0.18), (0.38, −0.18), (0.38, 0.12), (0.23, 0.23), (−0.38, 0.23) m. All nine IDs, definition IDs, positions and rotations matched the export on import and reopen. [Expected records](../tests/fixtures/mixed-junction.trackapp) · [Observed records](evidence/phase-2-gnome.json) |
| Connectors and joints | Every connector matched its hosted world position within 10⁻¹² m. The saved pairs (part, connector) were **(2, 1) ↔ (6, 0)** at (−0.008361485, 0.141987334) m, **(3, 2) ↔ (8, 0)** at (0.103486112, −0.066687110) m and **(4, 3) ↔ (9, 0)** at (0.263648914, 0.093849518) m. Both endpoint identities and positions passed for all three. [Hosted measurements](../tests/fixtures/mixed-geometry.json) |
| Navigation | Each launch checked both rails at three stations per hosted segment, including the curve, turnout branches and crossing routes. Marker pixels matched all three hosted joint positions after initial display, compositor resize, drag pan, zoom and fit. Fitted frames also matched all five boundary corners. Maximizing changed the measured canvas from 720 × 624 to 2600 × 1443 logical pixels on both launches. |
| Failure recovery | Seven picker imports failed as expected for malformed JSON, unsupported version, duplicate ID, out-of-range coordinate, missing definition, missing library and invalid connector. A second SQLite connection held a shared read lock while a rename and a valid import attempted to commit. Each failed visibly and rolled back. After every failure the canvas pixels, layout identity, title and saved entries were preserved. Restart found no partial entry or rename. [`check_failures`](../tools/gnome/exercise_library.py) |

The eight Phase 1 regression tests passed before code changes. The final suite passed all 12 portable, desktop, trace-audit and review-link tests. The original GNOME Open workflow also passed on the finished viewer with eight rejected replacements and zero IP attempts. Its raw trace is retained under `.verification/run-Z8wfQ7gq/`.

## Runtime and reproduction

Ubuntu 26.04.1 LTS, GNOME Shell 50.1, Wayland session and Qt `wayland` backend on DP-1. Window device-pixel ratio was 1⅓, screen device-pixel ratio 2. The test used CPython 3.14.4, Qt and PySide6 Essentials 6.12.0, shiboken6 6.12.0, SQLite 3.46.1, systemd 259.9 and strace 6.19. Qt emitted text-input focus warnings during dialog automation. The dialogs completed successfully.

From the repository root, launch the viewer or run the regression and live acceptance commands as follows.

```sh
.venv/bin/python -m trackplanner
QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests -v
bash tools/gnome/verify.sh phase2
```

The launcher uses a fresh data, cache and configuration directory and preserves desktop IPC. Both processes inherit the same restrictions and data path. For each mode, the substantive enforcement and tracing commands are shown below. The launcher supplies ROOT, OUT, MODE and the current display environment. The separate restriction control confirmed denial of IPv4 and IPv6 stream and datagram socket creation and allowed Unix-domain sockets.

```sh
systemd-run --user --wait --pipe --collect --working-directory="$ROOT" \
  -p 'RestrictAddressFamilies=AF_UNIX AF_NETLINK' -p NoNewPrivileges=yes \
  -p SystemCallArchitectures=native -p 'SystemCallFilter=~io_uring_setup' \
  --setenv="PYTHONPATH=$ROOT" --setenv="XDG_DATA_HOME=$OUT/data" \
  --setenv="XDG_CACHE_HOME=$OUT/cache" --setenv="XDG_CONFIG_HOME=$OUT/config" \
  strace -f -yy -s 160 -o "$OUT/$MODE/trace.log" "$ROOT/.venv/bin/python" \
  tools/gnome/exercise_library.py "$OUT/$MODE" "$MODE"
"$ROOT/.venv/bin/python" tools/gnome/audit_trace.py "$OUT/$MODE/trace.log"
```

| Trace | Tasks including threads | Unix socket or socket-pair calls | Netlink | IP attempts | Application listeners or custom peers | Browser engines or webviews |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Import, rename, invalid imports and failed commits | 1,409 | 51 | 2 | 0 | 0 | 0 |
| Restart and reopen | 18 | 6 | 0 | 0 | 0 | 0 |

Unix-domain peers included Wayland, D-Bus, accessibility, GVfs and local account lookup. The import trace also recorded bubblewrap, its `true` probe and the glycin SVG decoder. The two netlink sockets served helper namespaces. The second viewer executed only Python. The raw traces, full audits, render reports and control output are retained locally under `.verification/run-2i4McaT0/`, with separate `import/` and `reopen/` directories. The portable evidence record includes trace hashes, process IDs, peer counts, geometries and measured sizes. [Acceptance evidence](evidence/phase-2-gnome.json)

All requested Phase 2 checks passed for the six packaged definitions and the tested desktop. The 100% secondary monitor, other catalogs and scales, file versions 1 and 2, and other operating systems remain unverified. Phase 3 subsequently verified editing and export. Installation remains deferred. [Editor review](phase-3-review.md) [Compatibility table and fixture provenance](files-and-data.md#native-compatibility)
