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
- **Security** - Ignores sensitive content (private keys, tokens, key=value secrets)
- **Export** - Export clipboard history to a text file

## Requirements

- Ubuntu 22.04+ (X11 or Wayland)
- Python 3.10+
- PyQt6
- pynput (X11 only)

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

The global hotkey (Super+V) requires `pynput` on X11. On GNOME, AngkorCopy configures a GNOME custom shortcut instead, which works on both X11 and Wayland.

On Wayland, `pynput` and the `keyboard` library cannot capture global hotkeys. Use the GNOME shortcut (configured automatically on GNOME) or bind a shortcut manually to `python3 /path/to/main.py --toggle`.

### Auto-start

Auto-start is enabled by default. A `.desktop` file is created in
`~/.config/autostart/` so AngkorCopy launches when you log in.

Toggle it at any time from the system tray menu ("Start on login"); the
change is applied immediately by creating or removing
`~/.config/autostart/angkorcopy.desktop`. You can also disable it manually:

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

The directory is mode 0700 and the database and log files are mode 0600.

## Security limitations

AngkorCopy filters out content that looks like a secret: private key headers, common token formats (such as `ghp_...`, `AKIA...`, JWTs) and `key=value` secrets.

A random password with no surrounding context cannot be detected reliably. AngkorCopy also honors clipboard hints provided by password managers (for example the KDE password manager hint) and skips that content. If your password manager does not set a hint, copy a labelled value (such as `password: ...`) instead.

## Wayland limitations

- Global hotkeys: `pynput` and `keyboard` do not work on Wayland. On GNOME, AngkorCopy sets up a GNOME custom shortcut for `Super+V`. On other Wayland compositors, bind a shortcut to `angkorcopy --toggle` (or `python3 /path/to/main.py --toggle`) manually.
- Paste simulation: `wtype` works on wlroots-based compositors. `ydotool` works on most compositors but needs the `ydotoold` daemon running. On GNOME Wayland, automatic paste may not work; the text is copied to the clipboard and you can paste with `Ctrl+V`.
- Clipboard monitoring uses Qt and works on both X11 and Wayland.

## Troubleshooting

- **Super+V not working**: On X11, install `pynput`. On Wayland, use the GNOME shortcut or bind a manual shortcut (see Wayland limitations).
- **Clipboard not detected**: Ensure `wl-clipboard` is installed on Wayland:
  ```bash
  sudo apt install wl-clipboard
  ```
- **PyQt6 installation issues**:
  ```bash
  sudo apt install python3-pyqt6
  pip install pyqt6
  ```