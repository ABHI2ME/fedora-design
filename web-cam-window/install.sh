#!/usr/bin/env bash
set -e

echo "Installing PyQt6 multimedia dependencies..."
sudo dnf install -y python3-pyqt6 qt6-qtmultimedia

echo "Installing scripts to ~/bin..."
mkdir -p "$HOME/bin"
cp "$(dirname "$0")/cam-circle.py" "$HOME/bin/cam-circle.py"
cp "$(dirname "$0")/toggle-cam.sh" "$HOME/bin/toggle-cam.sh"
chmod +x "$HOME/bin/cam-circle.py" "$HOME/bin/toggle-cam.sh"

echo "Creating application launcher..."
mkdir -p "$HOME/.local/share/applications"
cat << DESKTOP > "$HOME/.local/share/applications/cam-circle.desktop"
[Desktop Entry]
Name=CamCircle
Comment=Floating webcam overlay for screen recording
Exec=$HOME/bin/cam-circle.py
Icon=camera-web
Terminal=false
Type=Application
Categories=AudioVideo;Video;
DESKTOP

echo "Done! Next: set a KDE Window Rule (Title: CamCircle -> Keep Above: Force Yes) and bind Meta+Shift+C to $HOME/bin/toggle-cam.sh"
