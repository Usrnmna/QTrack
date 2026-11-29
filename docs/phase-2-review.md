# Phase 2 review — local plan library

Two viewer processes on the existing Ubuntu GNOME desktop verified a complete import, rename and reopen. Both library entries survived removal of the disposable source paths, seven invalid imports and two failed database commits. The reopened mixed layout matched the hosted export and the independent hosted geometry measurements. Both launch-to-exit traces recorded zero IP socket attempts. [Rendering and trace evidence](evidence/phase-2-gnome.json) · [Reopened window](images/phase-2-library.png)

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

Two independent Wayland launches on DP-1 at 133⅓% reopened both source-independent entries. Twelve regression tests passed. Run `bash tools/gnome/verify.sh phase2` on GNOME Wayland. [Verification launcher](../tools/gnome/verify.sh) · [Current installation and verification](phase-4-review.md)
