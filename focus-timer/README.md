# Focus Timer for Fedora KDE

## Install
Extract this folder, open a terminal inside it, and run:

```bash
sudo dnf install python3-pyside6
bash install.sh
```

Then search **Focus Timer** in the KDE application launcher.
To try without installing: `/usr/bin/python3 timer.py`.

## Use
- Set hours/minutes/seconds; Start, Pause/Resume and Reset control one shared countdown.
- Minimise the main window or click Show floating timer to display the compact window.
- Switch Square ring / Horizontal bar in the main window or use ⇄ on the compact window.
- Drag the compact header, ring, or time to move it. ↗ restores the main window.
- The keep-above checkbox controls floating window stacking. KWin ultimately controls placement/stacking.
- Reset restores the set duration and unlocks duration editing. Zero duration cannot start.
- Completion displays “Time is up!”, sends a tray notification and requests the system beep. Audible sound depends on desktop sound settings; Do Not Disturb may suppress notifications.
- Closing the main window or choosing Quit exits. Closing the compact window restores the main window.
- Duration, layout and keep-above preference persist; active countdowns do not survive app exit/reboot.
- Suspend time counts toward the countdown. If it expires during sleep, completion is delivered when the app runs again after wake.

## Compatibility and updates
Uses Python 3 and public Qt 6 / PySide6 widget APIs. Install dependencies through Fedora DNF, not pip, so Fedora upgrades Python and Qt bindings together. There is no Plasma shell extension, private KDE API, daemon or system-file patch. Qt's system palette, fonts, widget style and scaling are used; the custom progress ring follows palette colours. The floating window is a separate frameless desktop window, not a panel/taskbar widget.

Wayland dragging uses QWindow.startSystemMove instead of forced coordinates. KWin decides initial placement. This package has been checked with offscreen Qt tests; actual Fedora KDE Wayland dragging, minimisation, notification delivery and theme changes still need validation on your computer. No software can promise it will never need maintenance after future OS updates.

Theme integration depends on your system Qt platform theme. Do not set QT_QPA_PLATFORMTHEME or force a widget style just for this app. Some third-party themes do not style custom painting; colours still follow the Qt palette.

To update, extract a new version and rerun `bash install.sh` after closing the app. To uninstall, remove `focus-timer` and `applications/org.abhi.FocusTimer.desktop` under `${XDG_DATA_HOME:-~/.local/share}`. Preferences are in `~/.config/AbhiApps/FocusTimer.conf` (or your XDG_CONFIG_HOME).

## Developer checks
`QT_QPA_PLATFORM=offscreen python3 test_timer.py`

Sources: https://packages.fedoraproject.org/pkgs/python-pyside6/python3-pyside6/ and https://doc.qt.io/qt-6/qwindow.html#startSystemMove

## Version 3: smaller floating timer, always-visible controls

Hover hiding has been removed entirely. The top two icons are centred with no title text. The horizontal window is 210 × 140 logical pixels (previously 320 × 160). The ring window is 194 × 254 (previously 260 × 320); its dial is 170 × 170 instead of 230 × 230. KDE display scaling may enlarge these on screen. Hour-length countdowns use a smaller font to fit.

While running, only Pause appears below the countdown. When paused, Resume and Reset appear. Header icons and applicable controls stay visible. Drag the numbers, ring, or blank background to move the window. Both layouts share one countdown and one set of controls.

### Update without duplicate apps
Close the existing timer first. Extract this updated ZIP, enter its `kde-timer` folder, then run `bash install.sh`. This replaces the same installed `timer.py` and the same application launcher entry. Preferences remain. Reopen Focus Timer. Do not run the old extracted copy. You do not need to reinstall the dependency.

### KDE Wayland always-on-top fix (one-time setup)
The Qt checkbox is a window-manager request, not enforcement. If it is ignored:

1. Open KDE System Settings → Window Management → Window Rules (or search “Window Rules”).
2. Choose Import and select `Focus-Timer-Always-On-Top.kwinrule` from this extracted folder.
3. Apply. Restore and reopen the floating timer, or restart Focus Timer.
4. Click another normal application to verify the timer remains above it.

The rule matches the application's ID and the exact compact title, so it does not pin the main timer window. It uses **Keep above other windows → Force → Yes**. While this rule is enabled, it overrides the app's checkbox. To turn it off, disable/delete this specific rule in Window Rules. Import once; edit the existing rule if needed instead of repeatedly importing it.

If KDE does not match the imported app ID, edit that rule and choose **Detect Window Properties**, then click the floating timer. Use its detected Window class and retain **Window title → Exact match → Focus Timer — compact**. Do not broaden the rule to all windows.

This does not bypass lock screens or secure system overlays. Actual KWin rule matching and stacking must be checked on your Fedora desktop; this build environment does not run KDE Wayland.


## Version 4: Timer + Stopwatch

Use the highlighted **Timer / Stopwatch** segmented switch at the top of the main window. The stopwatch counts upwards from zero; Start, Pause, Resume and Reset work on the selected page only. Switching pages does not pause or reset either clock. Both can run together; a timer completion notification is still sent while viewing the stopwatch.

The floating window follows the selected page, supports both compact layouts, and keeps the always-visible icon controls. While running it shows Pause; when paused it shows Resume and Reset. Reset stops the stopwatch and returns it to zero. In stopwatch ring mode, the ring completes one revolution per minute; the digits show total elapsed time, including hours when needed. To switch modes from floating, use the restore icon and select the other page.

Stopwatch elapsed time includes laptop suspend, excludes paused time, and is not restored after exit/reboot. The last selected page is remembered. The same installation path, launcher, preferences and stable floating window title are retained, so the existing KWin rule applies to both modes. Close the app and rerun `bash install.sh` to update in place.
