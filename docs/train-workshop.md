# Check a layout against its trains

Open the [switching yard](examples/switching-yard.trackplan) and choose **View → Train workshop…**. The workshop works on a read-only plan. Choose **File → Create editable local copy** to save vehicle dimensions or extend the siding. A new blank board is ready for catalog placement with the workshop closed.

## Measure usable track

Select a train. **Usable from** identifies the first section and direction by entry and exit connector. **Usable through** includes the selected last section, or follows the reachable route to its end. A closed circuit contributes one lap. Use these two controls to bound a station track as well as a siding. **Turnout** and **Points** choose a placed turnout and its active road. A train approaching the back of misaligned points stops there. At a diamond each line continues across its own road.

In the example, turnout 1 faces the approach. A train standing clear of the points must fit entirely beyond turnout exit `1[2]`. Choose **Track 8 · 1 → 0** and **End of route**. The usable length starts at `8[1]`, passes the joint `8[0] ↔ 9[1]`, and ends at the open `9[0]`. Both sections measure 127 mm. The approach and the shared turnout lead lie outside this interval. The clearance boundary in this exercise is a model assumption. On a real layout, allow for the actual fouling point.

| Train | Coupled locomotive + car | Minimum radius | Vehicle height | Margin on 254 mm siding |
| --- | --- | --- | --- | --- |
| Short local | 80 + 120 mm | 250 mm | 85 mm | 54 mm spare |
| Long freight | 120 + 180 mm | 350 mm | 95 mm | 46 mm shortfall |

At the clearance boundary the siding centerline is 16.44 mm from the through line. Both profiles use a 14 mm body width and 65 mm pivot spacing. All vehicle dimensions in the example are synthetic. For measured stock, open **Profile…**, enter the coupled lengths in locomotive-first order and record their source. Supply the minimum radius, tallest height, and width and pivot spacing of the design vehicle for clearance checks. An empty optional dimension produces an unknown reading when a check needs it. Saving an existing name updates that profile. A new name adds a train. Plans without a roster offer an estimate based on running gauge.

Readings update when the train, points, route interval, plan geometry or display unit changes. Inch readouts use ruler fractions down to 1/64 in. Checks use the underlying model dimensions. Select a result and press **Locate** to frame the affected track. Checking and locating do not add Undo steps.

![Long freight selected with a 46 mm shortfall and the start of the siding marked](images/train-siding.png)

## Try the repair

With the long train selected on the original siding, select the usable-length result and choose **Preview extension…**. The preview repeats the final sectional straight and shows its article, indexed connection and predicted fit. It checks the new joint, board and openings, overlapping trackbeds and continuity of any known endpoint grade. The proposal carries a known grade onto the extension. An unprofiled siding can still be extended.

**Escape** discards the preview. **Apply** joins `10[1]` to `9[0]` in one edit. The usable siding becomes 381 mm, leaving the long train 81 mm spare. **Undo** restores the 46 mm shortfall. **Redo** reinstates the extension.

![Proposed S-127 highlighted on the board with its indexed connection and predicted 81 mm margin](images/train-extension.png)

## Inspect curves and an overpass

The workshop compares the train’s minimum radius with sectional curves and flex track. **Locate** marks the tightest bend on freehand flex. The [construction fixture](construction-workshop.md#reference-measurements) follows the parabola (300t, 150t²) mm, with its tightest radius of 300 mm at the start. The short local has 50 mm spare. The long freight needs another 50 mm.

Open the [garden overpass](examples/garden-overpass.trackplan) and enter a profile using the dimensions above. At the bridge, the upper railhead is 120 mm above the datum. The 5 mm bed and 15 mm deck put the underside at 100 mm. The lower railhead is at 10 mm, giving 90 mm for the vehicle. An 85 mm vehicle clears by 5 mm. A 95 mm vehicle exceeds the clearance by 5 mm. Missing deck thickness, lower railhead elevation or vehicle height is identified in the reading.

![Long freight at the garden overpass with 90 mm available and 95 mm required](images/train-overpass.png)

Station-platform side clearance measures from the centerline to the near platform edge. On a circular curve the wheel pivots form a chord. The middle of the car swings inward and its outer corners swing outward. For example, on a 300 mm radius, a 150 mm body with 120 mm pivot spacing and 20 mm width needs 16.061 mm on the inside. A platform edge 13 mm from the centerline therefore intrudes by 3.061 mm. This calculation models a rectangular design vehicle on a constant-radius bend. A varying curve without a suitable local radius produces an unknown lateral reading.

## Switch a car into the siding

Start with the original two-section siding and **Short local**. In the **Shunting** tab:

1. Set turnout 1 to **Through**. Set **Place rear at** to **Track 7 · 0 → 1** and choose **Place train at start**. The locomotive faces the approach. The full consist must fit ahead of the start.
2. Choose **Forward**. Use **Run** and **Stop**, or **Move to next joint** for precise moves. Pull to the far end of the approach. The train occupies tracks 3 and 4. The points can move when the last vehicle has cleared track 1.
3. Choose **Diverging** and **Reverse**. Back to the open end of the siding. The locomotive and car now occupy tracks 8 and 9. Select **Uncouple last car**.
4. Choose **Forward** and pull away. At the end of the approach the locomotive occupies track 4. The car stays on track 9, and track 8 is clear. To collect the car, reverse until the rear couplers meet and choose **Couple**.

![Shunting controls and occupied sections after the locomotive leaves the car on the siding](images/train-shunting.png)

The native plan saves track, indexed joints, elevation profiles and the named roster. Turnout choices, the selected train, speed, direction and vehicle positions belong to the running session. Reopening starts with the first turnout road and no placed vehicles. Changing trains or editing the plan clears vehicle positions. Closing the workshop pauses driving. **Save native copy as…** retains a roster for use with either catalog backend.

## Switching fixture routes

Each triple below is `(part, entry, exit)`. The same physical joints serve travel in reverse, with the sequence reversed and entry and exit swapped.

| Position | Expected route from the approach |
| --- | --- |
| Through | (4,1,0), (3,1,0), (2,1,0), (1,0,1), (5,1,0), (6,1,0), (7,1,0) |
| Diverging | (4,1,0), (3,1,0), (2,1,0), (1,0,2), (8,1,0), (9,1,0) |

[Focused calculation and Qt tests](../tests/test_train_workshop.py) · [GNOME walkthrough and cross-backend reopen](../tools/gnome/exercise_trains.py)

