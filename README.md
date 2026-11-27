# Open Source Universal Converter (OSUC)

A free, 100% offline, privacy-first file converter and background remover that runs directly on your device with no external servers.

- **CLI (`osuc`)**: Fast, intuitive command-line converter (`osuc /path/to/file.mov to output.mp4`).
- **GUI (`OSUC.app` / `osuc-gui`)**: Sleek desktop app for macOS, Windows, and Linux with System/Dark/Light themes and live preview.

---

## Supported Formats

| Category | Formats |
| :--- | :--- |
| **Images** | `png`, `jpg`, `jpeg`, `webp`, `bmp`, `tiff`, `gif`, `ico`, `pdf`, `svg` |
| **Background Removal** | Local AI background removal via `rembg` (`--remove-bg`) |
| **Audio** | `mp3`, `wav`, `flac`, `ogg`, `aac`, `m4a` (requires `ffmpeg`) |
| **Video** | `mp4`, `mkv`, `avi`, `mov`, `webm` (requires `ffmpeg`) |
| **Data & Docs** | `json` <-> `csv`, `md`/`txt` -> `html`, plain `txt` |

---

## Installation

### Option 1: Install CLI (`osuc`)

```bash
git clone https://github.com/jin951/Open-Source-Universal-Converter-OSUC-.git
cd Open-Source-Universal-Converter-OSUC-
chmod +x install.sh
./install.sh
```

Or install directly with `pip`:

```bash
pip install .
```

For audio/video conversions, install `ffmpeg` (e.g. `brew install ffmpeg` on macOS).
For background removal, install `rembg` (`pip install rembg`) and download models (`rembg d`).

---

## Usage

### CLI (`osuc`)

```bash
# Natural syntax
osuc /path/to/file.mov to output.mp4
osuc /path/to/logo.svg to png
osuc /path/to/photo.jpg to webp

# Remove background (uses local rembg)
osuc /path/to/photo.png --remove-bg
osuc /path/to/photo.jpg to png --remove-bg

# Save output to a specific folder (-d / --output-dir)
osuc /path/to/video.mp4 --to mkv -d ./converted

# Replace the original file (--replace)
osuc /path/to/image.png to jpg --replace
```

### GUI (`OSUC.app` / `osuc-gui`)

On macOS, double-click `OSUC.app`, or run:

```bash
osuc-gui
```

1. Click **Select File(s)** to choose your file(s).
2. The **Convert to** menu automatically filters to valid formats for that file type.
3. Toggle **Remove Background (rembg)** or **Replace Original** if needed.
4. Click **CONVERT NOW →** and view the preview right in the app.
