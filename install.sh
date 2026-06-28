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
    sudo apt install -y python3-pyqt6 python3-pip wl-clipboard xclip
elif command -v pacman &> /dev/null; then
    sudo pacman -Sy --noconfirm python-pyqt6 python-pip wl-clipboard xclip
else
    echo "Unsupported package manager. Please install PyQt6 manually."
fi

# Install Python packages
echo ""
echo "Installing Python packages..."
pip3 install -r requirements.txt

# Install application
INSTALL_DIR="$HOME/.local/share/angkorcopy"
mkdir -p "$INSTALL_DIR"
cp -r . "$INSTALL_DIR/"

# Create desktop entry
DESKTOP_FILE="$HOME/.local/share/applications/angkorcopy.desktop"
cat > "$DESKTOP_FILE" << EOF
[Desktop Entry]
Type=Application
Name=AngkorCopy
Comment=Clipboard History Manager
Exec=python3 -m clipmaster.main
Path=$INSTALL_DIR
Icon=$INSTALL_DIR/assets/icon.svg
Terminal=false
Categories=Utility;
StartupNotify=false
EOF

chmod +x "$DESKTOP_FILE"

# Create autostart entry
AUTOSTART_DIR="$HOME/.config/autostart"
mkdir -p "$AUTOSTART_DIR"
cp "$DESKTOP_FILE" "$AUTOSTART_DIR/"

# Create launcher script
LAUNCHER="$HOME/.local/bin/angkorcopy"
mkdir -p "$HOME/.local/bin"
cat > "$LAUNCHER" << 'EOF'
#!/bin/bash
cd "$HOME/.local/share/angkorcopy" && python3 -m clipmaster.main "$@"
EOF
chmod +x "$LAUNCHER"

echo ""
echo "Installation complete!"
echo ""
echo "To run AngkorCopy:"
echo "  angkorcopy"
echo ""
echo "Or run directly:"
echo "  python3 -m clipmaster.main"
echo ""
echo "Press Super+V to open clipboard history."
echo ""
echo "NOTE: For Wayland support, install wl-clipboard:"
echo "  sudo apt install wl-clipboard"
