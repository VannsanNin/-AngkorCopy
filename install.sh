#!/bin/bash
set -e

echo "Installing AngkorCopy - Clipboard History Manager"
echo "================================================"

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python version: $PYTHON_VERSION"

# Install system dependencies
echo ""
echo "Installing system dependencies..."
if command -v apt &> /dev/null; then
    sudo apt update
    sudo apt install -y python3 python3-venv python3-pyqt6 wl-clipboard xclip
elif command -v pacman &> /dev/null; then
    sudo pacman -Sy --noconfirm python python-pyqt6 wl-clipboard xclip
else
    echo "Unsupported package manager. Please install PyQt6 manually."
fi

# Always operate from the script's own directory so relative paths work
# no matter where the installer is launched from.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Install application
INSTALL_DIR="$HOME/.local/share/angkorcopy"
if [ "$SCRIPT_DIR" = "$INSTALL_DIR" ]; then
    echo "Error: script directory ($SCRIPT_DIR) is the install directory ($INSTALL_DIR)." >&2
    echo "Refusing to copy the project into its own install directory." >&2
    exit 1
fi
mkdir -p "$INSTALL_DIR"

# Remove previous install (keep user data in ~/.angkorcopy)
rm -rf "$INSTALL_DIR"
mkdir -p "$INSTALL_DIR"

# Copy project files, excluding git and virtual environments
cp -r . "$INSTALL_DIR/"
rm -rf "$INSTALL_DIR/.git" "$INSTALL_DIR/venv" "$INSTALL_DIR/.venv" "$INSTALL_DIR/env"
find "$INSTALL_DIR" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true

# Create virtual environment in install directory
echo ""
echo "Creating virtual environment..."
python3 -m venv "$INSTALL_DIR/venv"

# Install Python packages into the venv
echo ""
echo "Installing Python packages..."
"$INSTALL_DIR/venv/bin/pip" install --upgrade pip
"$INSTALL_DIR/venv/bin/pip" install -r "$INSTALL_DIR/requirements.txt"

# Create desktop entry
DESKTOP_FILE="$HOME/.local/share/applications/angkorcopy.desktop"
mkdir -p "$(dirname "$DESKTOP_FILE")"
cat > "$DESKTOP_FILE" << EOF
[Desktop Entry]
Type=Application
Name=AngkorCopy
Comment=Clipboard History Manager
Exec=$INSTALL_DIR/venv/bin/python -m clipmaster.main
Path=$INSTALL_DIR
Icon=$INSTALL_DIR/clipmaster/assets/icon.svg
Terminal=false
Categories=Utility;
StartupNotify=false
EOF

chmod +x "$DESKTOP_FILE"

# Create autostart entry
AUTOSTART_DIR="$HOME/.config/autostart"
mkdir -p "$AUTOSTART_DIR"
cp "$DESKTOP_FILE" "$AUTOSTART_DIR/angkorcopy.desktop"

# Create launcher script
LAUNCHER="$HOME/.local/bin/angkorcopy"
mkdir -p "$HOME/.local/bin"
cat > "$LAUNCHER" << EOF
#!/bin/bash
cd "$INSTALL_DIR" && "$INSTALL_DIR/venv/bin/python" -m clipmaster.main "\$@"
EOF
chmod +x "$LAUNCHER"

echo ""
echo "Installation complete!"
echo ""
echo "To run AngkorCopy:"
echo "  angkorcopy"
echo ""
echo "Or run directly:"
echo "  $INSTALL_DIR/venv/bin/python -m clipmaster.main"
echo ""
echo "Press Super+V to open clipboard history."
echo ""
echo "NOTE: For Wayland support, install wl-clipboard:"
echo "  sudo apt install wl-clipboard"