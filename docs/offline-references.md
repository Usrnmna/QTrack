# Offline reference collections

Open **View → Offline reference collections…** to browse an N scale starting layout, a room survey with framing cuts, equipment dimensions and a two-rail wiring example. Browsing leaves the current layout and Undo history intact. **Create example layout** opens a new editable copy. Use **File → Save to library** or **Save native copy as…** to retain the survey and wiring with the track.

## Generate and inspect the starting layout

The Atlas N workshop loop is an original QTrack example on a 1,200 × 800 mm board. Twelve Atlas Code 80 article 2510 sections form a 495.3 mm centreline diameter. Each has a 247.65 mm centre radius and 30° sweep. **Starting layout** lists each instance ID and native article ID, followed by its indexed connections. Connector 1 on each section joins connector 0 on its successor. Section 12 closes against section 1. The room design reserves working space along the east edge. [Atlas 2510 radius](https://shop.atlasrr.com/p-1263-n-9-3-4-radius-track-6-pcs.aspx) · [QTrack geometry](../catalog/parts/n-atlas-c80.toml)

Reopen the saved library plan and choose **View → Offline reference collections…** again. Displaying an example without creating it uses the packaged design. Opening the collection while a reference plan is active reads that plan’s current room, board, track and wiring.

## Read the room and cut list

The survey uses full-size millimetres from the board’s southwest corner. The board extends east along X and north along Y. Its surrounding room is 3,300 × 2,600 mm. The 800 mm door sweeps through 90° from the southwest room corner. A cabinet covers X = 1,800–2,400 and Y = 100–700. The east board edge at X = 1,200 therefore leaves **600 mm clear**, 150 mm short of this design’s 750 mm working aisle.

The small blue shed represents an assumed 8,000 × 4,800 × 4,000 mm prototype at 1:160. Its model footprint is 50 × 30 mm, with a 25 mm height. The room, stock, shed and working-space dimensions are example design inputs. The aisle target is a workshop planning choice.

The frame uses 19 × 64 mm stock standing on edge, square butt joints and two interior braces. The two long sides run the full board length. Two ends and two braces fit between them.

| Frame members | Quantity | Finished length |
| --- | ---: | ---: |
| Long sides | 2 | 1,200 mm |
| Ends and interior braces | 4 | 800 − 2 × 19 = 762 mm |

**Edit → Shape board…** changes the actual board. Reopening the collection recalculates the cuts and east aisle for an axis-aligned rectangular board. Other outlines retain the survey drawing and require a custom frame. In an editable library plan, adjust **Required east aisle** to preview a different target. **Apply changes** saves the draft to the editor as one Undo step. A 600 mm available aisle meets a 600 mm target exactly. Stock lengths in the list exclude saw kerf and waste. [Board controls](construction-workshop.md#shape-the-board)

![Room plan showing the door swing, board, cabinet, east access envelope and framing report](images/reference-room.png)

## Interpret equipment evidence

| Equipment | Reported value | Basis and applicability |
| --- | --- | --- |
| Amtrak Amfleet I | 85 ft prototype length | Amtrak’s planning length scales to an estimated 161.925 mm at 1:160. [AMT-3, p. 117](https://www.amtrak.com/content/dam/projects/dotcom/english/public/documents/corporate/foia/exhbits-1-45/exhibit-e-1-amtrak-specification-2022-amt-3.pdf) |
| Nickel Plate Road automobile boxcar, 23700–23715 | 40 ft 6 in inside, 44 ft 9 in between coupler pulling faces | The drawing’s coupler length scales to an estimated 85.249 mm at 1:160. Allow for the actual model’s couplers. [Railroad drawing, Group 2, Sheet 4](https://static1.squarespace.com/static/5be23b9196d455a4b380589c/t/5e0c1bbe8818570cab749aa0/1577851876162/1947%2BNKP%2BFreight%2BCar%2Bby%2BNumbers%2Bpart%2B1.pdf) |
| RhB Ge 4/4 II prototype | 12.96 m length | Railway specification for this locomotive class. [Rhätische Bahn](https://www.rhb.ch/en/geschaeftspartnerin/werbung/werbelok/) |
| LGB G gauge 28437, Ge 4/4 II no. 630 | Approximately 570 mm over buffers | Manufacturer’s model dimension, 2014 catalogue, pp. 40–41. [LGB catalogue](https://www.marklin.gr/media/pdf/Catalogs/LGB/14-2.pdf) |
| Broadway Limited Imports N scale NW2 | 0.48 oz-force drawbar pull. Seven two-bay hoppers hauled up a 1% grade | Measurements and operating observations on the reviewed NYO&W 123 sample. The reviewer inferred 12 free-rolling freight cars on straight level track. The specification lists a 9 in (228.6 mm) minimum radius. [Model Railroader test, p. 13](https://www.trains.com/wp-content/uploads/2025/07/MAG-MRR-SEP25.pdf) |

The equipment tab presents these records offline. Siding fit, hauling capacity on a particular layout and train-specific route warnings require additional measurements and train profiles.

## Trace a rail boundary

Each declared two-rail section has four terminals, named by section, connector and rail. A is the left rail looking along connector 0 towards 1. At two like-index ends the local direction reverses, so A faces B. Each physical rail carries current between its section’s ends. A geometric joint bridges the two facing terminals only when both ends conduct. The topology display groups terminals into continuous rail nets. Each net’s name uses its lowest section, connector and rail identity. A feeder identifies the two nets supplied at its attachment point.

The starting loop has **12 geometric joints**. Both rails at 12[1] are insulated from 1[0], leaving 22 conducting rail bridges across the other 11 joints. Each rail still reaches all 12 pieces by following the loop the other way. F1 at 1[0] and F2 at 7[0] therefore share a single two-rail block.

1. Reopen the plan and choose **Edit → Edit library plan**.
2. Open **View → Offline reference collections… → Wiring**. Select terminal **6[1]** and check **Rail A**. That rail splits, producing three rail nets. Then check **Rail B**. The four nets now form two separately feedable blocks, covering sections 1–6 and 7–12.
3. Choose **Apply changes**, save and reopen. Both feeders, their block membership and the insulated terminals persist. The twelve geometric joints still permit a complete route trace. A single Undo immediately after applying the second boundary restores the original wiring.

![Electrical reference showing two isolated blocks, their feeders and twelve geometric joints](images/reference-wiring.png)

The example models passive rail continuity on its declared two-rail sections. Moving those sections preserves their terminal identities. Copying or extending track adds ordinary geometric sections, with wiring confined to the originally declared sections. Disconnection immediately removes the corresponding electrical bridges. Power districts and automatic reversing require electrical supplies and switching devices. The circular example uses one district and ordinary through track. [Digitrax power management overview](https://www.digitrax.com/tsd/KB621/power-management-overview/) · [Digitrax reversing-section boundaries](https://www.digitrax.com/media/apps/products/autoreversing/ar1/documents/AR1.pdf)

## Native storage

The native version 3 envelope stores each room dimension, the wired section IDs, rail-specific insulated terminals and named paired feeders alongside the ordinary layout, profiles, board openings and flex fields. The file is self-contained. Read-only inspection can display the same survey and circuit trace. Flat v3 exchange cannot store room and wiring fields. Ordinary plans continue to use their existing representation. [File formats](files-and-data.md#native-editing-and-exchange) · [Portable fixtures](../tests/test_offline_references.py) · [Desktop controls and reopen fixture](../tests/test_reference_dialog.py)

## Verification record

Six focused tests passed on each catalog backend. They cover the generated section and joint identities, independently calculated circle diameter and length, survey and cuts after reopen, isolated rails and like-index terminal polarity, malformed native records, copy and movement semantics, and the Qt dialog’s read-only and edit modes. [Portable fixtures](../tests/test_offline_references.py) · [Qt walkthrough](../tests/test_reference_dialog.py)

On GNOME Wayland at 133⅓% scaling, a fresh SQLite-backed process generated and saved the example. A fresh JSON-backed process reopened it from the same isolated library. A second library passed the reverse sequence. Each process reproduced the 12 joints, 600 mm aisle, six framing cuts and two feeder assignments. Selecting one additional insulated rail produced three nets. Selecting both produced four nets across two independently feedable blocks. Apply and Undo retained all twelve geometric joints. The screenshots above show actual dialog captures. These checks exercise software geometry and reference topology. Physical cuts, locomotive operation and electrical continuity on a built layout were outside this verification.
