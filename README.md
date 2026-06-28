# AngkorCopy

A clipboard history manager for Ubuntu Linux inspired by Windows Clipboard History (Win+V).

## Features

- **Clipboard History** - Continuously monitors clipboard, saves up to 1000 entries
- **Global Hotkey** - Press `Super+V` (Windows key + V) to open the clipboard history popup
- **Search** - Search through clipboard history with real-time filtering
- **Dark Mode** - Built-in dark theme support
- **System Tray** - Runs in the background with system tray icon
- **Auto-start** - Optionally starts automatically on login
- **Smart Detection** - Detects URLs, email addresses; highlights pinned items
- **Security** - Ignores sensitive content (long strings from password managers)
- **Export** - Export clipboard history to a text file

## Requirements

- Ubuntu 22.04+ (X11 or Wayland)
- Python 3.10+
- PyQt6
- pyperclip
- pynput

## Installation

### Quick Install

```bash
# Clone or download the project
cd angkorcopy

# Install dependencies
pip install -r requirements.txt

# Run the application
python3 -m clipmaster.main
```

### Global Hotkey Setup

The global hotkey (Super+V) requires `pynput`. On Wayland, global hotkeys have limited support.
For best results, use X11 (default on Ubuntu 22.04, selectable from login screen).

### Auto-start

Auto-start is enabled by default. A `.desktop` file will be created in `~/.config/autostart/`.
You can toggle this from the application settings or by removing the file manually:

```bash
rm ~/.config/autostart/angkorcopy.desktop
```

## Usage

1. Launch AngkorCopy - it starts in the system tray
2. Copy text as usual - everything is saved automatically
3. Press `Super+V` anywhere to open the clipboard history popup
4. Use Up/Down arrows to navigate, Enter to paste
5. Type to search through history
6. Right-click items for Copy, Delete, or Pin options
7. Use the system tray icon to access additional features

## Building with PyInstaller

```bash
pip install pyinstaller
pyinstaller --name "AngkorCopy" --windowed --onefile \
    --add-data "clipmaster:clipmaster" \
    --hidden-import PyQt6.sip \
    clipmaster/main.py
```

The executable will be in the `dist/` directory.

## Storage

All data is stored locally in `~/.angkorcopy/`:
- `clipboard.db` - SQLite database with clipboard entries
- `angkorcopy.log` - Application logs

## Troubleshooting

- **Super+V not working**: Try running with `sudo` for raw key access, or switch to X11
- **Clipboard not detected**: Ensure `pyperclip` is installed with `wl-clipboard` on Wayland:
  ```bash
  sudo apt install wl-clipboard
  ```
- **PyQt6 installation issues**:
  ```bash
  sudo apt install python3-pyqt6
  pip install pyqt6
  ```
