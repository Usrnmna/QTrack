# Phase 1 verification — original native viewer

The first viewer was qualified with one Atlas straight on Ubuntu GNOME. The reference layout and rendering checks below describe that baseline. [Current candidate](releases/0.9.0-rc.2.md)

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

Eight regression tests and the isolated Wayland walkthrough passed. The trace covered 1,408 tasks and recorded zero IP socket attempts, application listeners or browser engines. The address-family control blocked IPv4 and IPv6. Run `bash tools/gnome/verify.sh phase1` to exercise the reference viewer workflow. [Driver](../tools/gnome/exercise.py) · [Restriction and trace setup](../tools/gnome/verify.sh)
