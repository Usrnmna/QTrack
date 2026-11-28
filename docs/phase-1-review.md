# Phase 1 review — native offline viewer

The viewer passed the direct Ubuntu GNOME acceptance run on November 27, 2026. The hosted reference export opened through a Qt file dialog, the tracks and joint aligned at fractional display scale, and the full process-tree trace recorded zero IP socket attempts. The Phase 1 catalog contained one straight definition. Phase 2 extended the catalog and added a persistent library. [Library walkthrough](phase-2-review.md) · [Current editor walkthrough](phase-3-review.md)

## Code walkthrough

| Step | Review bookmark | Contract |
| --- | --- | --- |
| Startup | [Module entry](../trackplanner/__main__.py) → [`main`](../trackplanner/desktop.py) → [`MainWindow`](../trackplanner/desktop.py) | `.venv/bin/python -m trackplanner` starts the Qt event loop and shows the drawing widget, toolbar and status bar. |
| Open | [`MainWindow.choose_file`](../trackplanner/desktop.py) → [`MainWindow.open_file`](../trackplanner/desktop.py) | The Open action uses an in-process Qt Widgets `QFileDialog` in existing-file mode, restricted to local file paths. Selection invokes the importer. Cancel retains the current view. |
| Parse | [`open_plan`](../trackplanner/importer.py) | Read at most 8 MiB plus one sentinel byte, decode strict UTF-8 JSON, check version 3, validate boundary points, then resolve the declared libraries. |
| Resolve tracks | [`load_catalog`](../trackplanner/catalog.py) → [numeric definition](../trackplanner/catalog.json) → [`Part.place`](../trackplanner/model.py) | Package resources supply the local definitions. Integer part IDs must be unique. Degrees specify counterclockwise rotation about a part's center. Translate the rotated outline, rails and ordered connectors into world meters. |
| Reconstruct joints | [`_joints`](../trackplanner/importer.py) → [`Endpoint`](../trackplanner/model.py) and [`Joint`](../trackplanner/model.py) | Resolve both saved ID/index pairs after placing all parts. Reject unknown parts, out-of-range indices and repeated use of a connector. Retain both coordinates if the saved ends differ. |
| Commit or report | [`LayoutCanvas.set_plan`](../trackplanner/canvas.py) · [`ImportFailure`](../trackplanner/importer.py) | Successful validation replaces the immutable layout and fits it. A failure displays the filename and error in the status bar and preserves the previous title, counts, model and camera. |
| Paint and navigate | [`LayoutCanvas.world_to_view`](../trackplanner/canvas.py) → [`LayoutCanvas.paintEvent`](../trackplanner/canvas.py) · [`LayoutCanvas.fit_view`](../trackplanner/canvas.py) · [`LayoutCanvas.zoom`](../trackplanner/canvas.py) | One transform maps Cartesian meters to logical pixels, reversing the y axis. It also places fixed-size joint markers. Fit includes tracks beyond the boundary. Resize refits a fitted plan or retains the current center after manual navigation. |

## Reference layout

The [hosted export](../tests/fixtures/atlas-pair.trackapp) has SHA-256 `81d5a0d8f1c15adf55006d8f1a7a8d593bd0e282cdda27bb50269c3d476f34e4`. The Phase 1 local catalog revision was `atlas-straight-1`, SHA-256 `368b2f3ccab8cf9bbb173d30883846d111bc111baddb4e0fc3e298acf21eed40`. Its inputs are dimensional facts, the exported identifier and connector order established by the saved joint. The implementation uses original Python and Qt drawing primitives. [Fixture provenance and catalog dimensions](files-and-data.md#native-phase-1-catalog-and-reference-export)

| Check | Expected from the hosted layout | Observed in the running viewer |
| --- | --- | --- |
| Boundary, ordered meters | (−1.219, −0.61), (1.219, −0.61), (1.219, 0.61), (−1.219, 0.61) | All four model vertices matched. Boundary-colored pixels appeared at all four projected corners on open, resize and fit. |
| Track | Two instances of `n-atlas-c80.S-127`. Part 1 at (0, 0), 44.688846511571576°. Part 2 at (−0.09028892112384039, −0.08931355284777853), 44.68884651157158°. | Two parts reported. The second center and angle matched exactly. Off-center samples on both rails matched both rotated placements in all five frames. An independent negative test detects deliberately horizontal rails. |
| Saved joint | Part 1 connector 1 → part 2 connector 0. Both near (−0.0451444605619202, −0.0446567764238893) m. | One joint reported. Both ID/index pairs matched and both endpoints were within 10⁻¹² m of the expected position. The orange marker matched the independent projected position on open, resize, pan, wheel zoom and fit. |
| Rejected imports | Malformed JSON, unsupported version, invalid coordinate, duplicate part ID, unknown library, missing definition, unknown joint part and invalid connector index | Each file opened through the dialog, produced the expected error and retained the prior model and pixel-identical canvas. The hosted export's SHA-256 matched after the run. |

[Captured fitted window](images/phase-1-fit.png) · [`ImportTests.test_hosted_export`](../tests/test_import.py) · [`ImportTests.test_invalid_records`](../tests/test_import.py) · [`DesktopTests.test_open_and_failed_replacement`](../tests/test_desktop.py)

## Direct Ubuntu GNOME verification

Run from the repository root in the logged-in desktop session after the [one-time dependency setup](../README.md#run-on-ubuntu-gnome).

```sh
python3 -m unittest discover -s tests -p test_import.py -v
QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests -v
tools/gnome/verify.sh
```

The first command needs only Python. The second adds widget and trace-reader regression checks. The third opens actual windows in the session, drives Open and navigation, checks the widget raster, closes the viewer and audits the trace. Its output names a private local directory under `.verification/` containing `render.json`, `audit.json`, `filter.log`, fitted and zoomed screenshots and the full syscall trace. [Linux verification launcher](../tools/gnome/verify.sh) · [`exercise`](../tools/gnome/exercise.py) · [`check_pixels`](../tools/gnome/exercise.py)

| Environment | Observed value |
| --- | --- |
| Host and desktop | Ubuntu 26.04.1 LTS, GNOME Shell 50.1, existing `ubuntu:GNOME` Wayland session |
| Qt platform and scale | Qt selected `wayland`. DP-1 Mutter logical scale 1.33333337, Qt window device-pixel ratio 1⅓ and Qt screen device-pixel ratio 2. The checks used the window raster's own device-pixel ratio. |
| Dependencies | CPython 3.14.4, PySide6 Essentials 6.12.0, shiboken6 6.12.0, Qt 6.12.0, systemd 259.9, strace 6.19 |
| File dialog | Qt Widgets local-file picker. Qt queried portal settings over the session bus. File selection and invalid-import recovery completed inside the viewer. Qt emitted a Wayland text-input focus warning during automation. |
| Isolation | A transient user service with a fresh application data, cache and config directory. A separate identically restricted control confirmed denial of IPv4 and IPv6 stream and datagram socket creation and successful Unix-domain socket creation. |

The launcher supplies the current desktop environment and fresh directories, then runs the equivalent of these commands. The address-family allowlist excludes both IP families, including loopback. The syscall restriction also closes the asynchronous ring creation path. Both settings apply to descendants. The control runs separately so its four deliberate IP attempts stay outside the viewer trace. [Restriction control](../tools/gnome/check_filter.py)

```sh
# ROOT and OUT stand for the repository and fresh evidence directory from verify.sh.
systemd-run --user --wait --pipe --collect --working-directory="$ROOT" \
  -p 'RestrictAddressFamilies=AF_UNIX AF_NETLINK' -p NoNewPrivileges=yes \
  -p SystemCallArchitectures=native -p 'SystemCallFilter=~io_uring_setup' \
  --setenv="PYTHONPATH=$ROOT" --setenv="XDG_DATA_HOME=$OUT/data" \
  --setenv="XDG_CACHE_HOME=$OUT/cache" --setenv="XDG_CONFIG_HOME=$OUT/config" \
  strace -f -yy -s 160 -o "$OUT/trace.log" \
  "$ROOT/.venv/bin/python" tools/gnome/exercise.py "$OUT"
"$ROOT/.venv/bin/python" tools/gnome/audit_trace.py "$OUT/trace.log"
```

The test driver starts Qt in the traced Python process and runs the production module entry point. The trace covers startup through exit, including threads and helper children. The auditor checks failed calls, sockaddr families, decoded socket descriptors, local peers, listeners, executable mappings and child executions. The run found zero IP socket attempts, zero application listeners or custom peers, and no browser engine or webview. [`audit`](../tools/gnome/audit_trace.py) · [`TraceTests.test_blocked_and_inherited_ip`](../tests/test_trace.py)

The final evidence directory on the test machine is `.verification/run-E93xvVvj/`. The trace covered 1,408 task IDs, including threads, and recorded 51 Unix-domain socket or socket-pair creation calls. The eight regression tests passed, including checks that the walkthrough's file links, heading anchors and named Python symbols resolve. [`ReviewTests.test_review_bookmarks`](../tests/test_review.py)

Unix-domain traffic included the Wayland compositor, session and system D-Bus, portal settings, accessibility and GVfs. Local account-service lookups included nscd, systemd userdb and SSSD. Anonymous Unix socket pairs served local IPC. Two `AF_NETLINK/NETLINK_ROUTE` sockets belonged to bubblewrap's helper namespaces. Executed programs were the viewer's Python interpreter, bubblewrap, its `true` probe and GNOME's `glycin-svg` image decoder.

Phase 1 establishes this result for the included definition, fixture and GNOME configuration. Subsequent catalog and storage results are recorded in the [Phase 2 review](phase-2-review.md).
