# Phase 3 review — native layout editing and exchange

The editor created a three-part layout on Ubuntu GNOME, saved it to the library, and reopened it in a second process. The exported file reopened through the native file picker and in the hosted planner. The hosted shopping list and the native parts list agreed. Both restricted native processes completed with zero IP socket attempts. [Acceptance record](evidence/phase-3-exchange.json) · [Editor screenshot](images/phase-3-editor.png)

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

The editor and restart traces recorded zero IP attempts across 1,404 and 1,399 tasks respectively. The development suite passed 21 tests. The hosted exchange ran separately in a disposable browser. Run `bash tools/gnome/verify.sh phase3` on GNOME Wayland. [Verification launcher](../tools/gnome/verify.sh) · [Current installation and verification](phase-4-review.md)


To repeat the hosted exchange, use the Phase 3 run directory as `OUT`, set `NODE_PATH` to Playwright and `CHROMIUM_PATH` to Chromium, then run `node tools/hosted/roundtrip.cjs "$OUT/edit/crossing-exchange.trackapp" "$OUT/hosted.json"`. [Hosted driver](../tools/hosted/roundtrip.cjs)
