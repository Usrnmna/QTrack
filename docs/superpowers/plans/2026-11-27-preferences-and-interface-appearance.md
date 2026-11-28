# QTrack Preferences implementation plan

Implement the [Preferences and interface appearance roadmap section](../../../ROADMAP.md#preferences-and-interface-appearance) in the existing Qt desktop app. This plan is for review before implementation.

## 1. Add Preferences and reuse the existing settings

- Add **Edit → Preferences…** with **Appearance**, **Layout**, and **Catalog** sections. Apply changes immediately so users can see their effect while the page is open.
- Keep the existing `QSettings` location and keys for measurement units, grid visibility, and catalog view. Route Preferences and the existing controls through the same update paths so changes stay synchronized in both directions.
- Add saved settings for theme, startup scale, and catalog exclusions. Fresh profiles use **System**, **Any scale**, and all brands and track systems. Verify that opening Preferences for the first time preserves choices saved by an earlier QTrack installation. [Desktop settings and controls](../../../trackplanner/desktop.py)

## 2. Add brand and track system checkboxes

- Add explicit brand identifiers and labels to the catalog’s existing system records. Carry the metadata through the catalog generator into SQLite and JSON. Use stable system IDs for individual checkboxes so choices survive changes to display names. Distinguish systems with shared names, such as Lionel FasTrack AC and DC. [Catalog system records](../../../catalog/systems.yaml)
- Use a three-state brand checkbox to show whether all, some, or none of its systems are included. Save exclusions by brand and system ID. An excluded brand also excludes systems added to that brand by later catalog updates.
- Apply the saved exclusions to the catalog list, type grid, and quick-placement choices. Keep the full catalog available when opening or editing saved layouts that contain omitted parts. If the filters leave no results, show an empty state that directs users to Preferences.

## 3. Add the startup scale and preserve connector filtering

- Add **Any scale** to standalone browsing and use the saved startup scale on launch. In **Any scale**, show all eligible circuit groups until the user narrows the results. Keep the existing circuit behavior for a specific scale.
- Keep the active browsing scale separate from the saved startup scale. When a connector is selected, use that connector’s scale, circuit, and compatibility rules. Restore the session’s browsing selections when the connector is cleared. Test both catalog views and quick placement against the same eligibility rules. [Catalog filtering](../../../trackplanner/catalog_browser.py)

## 4. Apply themes across the interface

- Read the saved theme before showing the main window. In **System**, follow Qt’s color scheme and react to palette changes while QTrack is open. In **Light** or **Dark**, apply the chosen appearance immediately. Verify the override on GNOME Wayland and use an application palette if the platform style does not honor Qt’s override. Qt 6.12 exposes the required appearance APIs, and its documentation notes that platform support for overrides varies. [Qt 6.12 appearance API](https://doc.qt.io/qt-6.12/qstylehints.html#colorScheme-prop)
- Use palette colors for standard widgets and define light and dark colors for custom drawing. Update the layout canvas, elevation profile, catalog thumbnails, and toolbar icons on a theme change. Preserve the open layout, selection, and zoom while repainting. [Layout canvas](../../../trackplanner/canvas.py) · [Elevation profile](../../../trackplanner/profile_panel.py) · [Action icons](../../../trackplanner/gui_icons.py)

## 5. Verify the feature and the installed upgrade

- **Automated checks.** Cover fresh and existing profiles, restart persistence, control synchronization, partial brand selection, empty results, and reopening a plan with an omitted system. Exercise connector compatibility and theme changes while a layout is open. Run the catalog checks and the full offscreen suite with both SQLite and JSON.
- **Installed GNOME Wayland check.** Upgrade a disposable installation from the last distributed bundle. Verify that existing settings and plans carry forward. With a layout open, switch system appearance, exercise both manual overrides, restart, and return to **System**. Inspect the Preferences page, menus, dialogs, catalog, layout canvas, and elevation workshop in both themes. [Installed verification procedure](../../phase-4-review.md#installed-acceptance)
- **Documentation and release.** Update the README with the Preferences location and startup behavior after verification. Apply the versioning policy to the complete set of changes when preparing the release candidate. [QTrack versioning policy](../../../VERSIONING.md)
