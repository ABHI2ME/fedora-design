#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
/usr/bin/python3 -c 'import PySide6.QtWidgets' 2>/dev/null || {
  echo 'First run: sudo dnf install python3-pyside6'; exit 1;
}
app_dir="${XDG_DATA_HOME:-$HOME/.local/share}/focus-timer"
desktop_dir="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
mkdir -p "$app_dir" "$desktop_dir"
install -m 644 timer.py "$app_dir/timer.py"
/usr/bin/python3 - "$app_dir" "$desktop_dir" <<'PY'
import pathlib, sys
app, desktop = map(pathlib.Path, sys.argv[1:])
def quote(s):
    return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"').replace('`', '\\`').replace('$', '\\$').replace('%', '%%') + '"'
(desktop / 'org.abhi.FocusTimer.desktop').write_text('[Desktop Entry]\nType=Application\nName=Focus Timer\nComment=Countdown with a floating ring or bar\nExec=/usr/bin/python3 ' + quote(app / 'timer.py') + '\nIcon=chronometer\nTerminal=false\nCategories=Utility;Clock;\nStartupNotify=true\n')
PY
if command -v update-desktop-database >/dev/null; then update-desktop-database "$desktop_dir"; fi
printf 'Installed. Open Focus Timer from your application launcher.\n'
