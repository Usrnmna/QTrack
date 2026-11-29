# Flip a handed article during placement

Select a turnout in the catalog list or type grid. For articles with a paired hand, the details show **Press H while dragging to flip hand**. Choose the approach or exit in **New track connector**, then drag the article onto the board. Hold the mouse button and press **H**. The thumbnail, article number and board outline change to the opposite hand. The status bar identifies its connector. Press **H** again to restore the original hand and connector.

Release over an eligible track end to create the joint shown by the square marker. Hold **Shift** to place freely. **Escape** cancels the drag. **Ctrl+Z** undoes the dropped track and its joints together.

![A Hornby R8074 row remains selected while the details, curved outline and connector 3 status show the R8075 preview joining an R600 straight.](images/handed-placement.png)

## Hornby fixture

1. On an empty board, drag an R600 straight into free space and save.
2. Search for R8074, select its row and set **New track connector** to **3**. Drag toward connector **1** of the straight. Press **H** while holding the pointer there.
3. The details show the right-hand R8075. Its two routes curve opposite to the R8074. Connector **3** is the 33.75° branch exit. Indices **0** and **2** are coincident at the throat and identify different routes.
4. Flip back to check the original outline. Flip again and cancel with **Escape**. Repeat the drag, flip once and release. The saved turnout ID is `ho-hornby.T-C2-R`. Its indexed joint is `[2, 3, 1, 1]` for this fixture.
5. Undo returns to the saved straight. Redo, explicitly save, then reopen the project from the library.

The development catalog records 110 article pairs. Each pair has two catalog IDs and an explicit connector map. Pairing requires an identifiable counterpart in the same system. The Atlas N Code 80 legacy `T-4L` combines two manufacturer numbers and has no unique opposite article. [Hornby catalog records](../catalog/parts/ho-hornby.toml) · [Catalog authoring](qt-and-catalog-review.md#edit-a-catalog-record)

The desktop walkthrough used a private GNOME Wayland session with Mutter virtual pointer and keyboard input, English controls and millimeters. The screenshot was taken with the button held before release. The Qt regression checks the right-hand branch displacement independently using the 438 mm radius and the 33.75° sweep. [Desktop gestures](../tools/gnome/exercise_magnetic.py) · [Regression checks](../tests/test_handed_placement.py)
