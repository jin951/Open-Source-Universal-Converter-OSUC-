# Open Source Universal Converter (OSUC)

A free, 100% offline, privacy-first file converter and background remover that runs directly on your device with no external servers.

## Files

- `osuc_cli.py` — Command-line interface (no GUI)
- `osuc_gui.py` — Desktop GUI (built with Python's `tkinter`)

## Features

- **Image Conversion**: `png`, `jpg`, `jpeg`, `webp`, `bmp`, `tiff`, `gif`, `ico`, `pdf` (via Pillow)
- **Background Removal**: Local AI background removal using `rembg`
- **Audio & Video Conversion**: `mp3`, `wav`, `flac`, `ogg`, `aac`, `m4a`, `mp4`, `mkv`, `avi`, `mov`, `webm` (via `ffmpeg`)
- **Data & Document Conversion**: `json` <-> `csv`, `md`/`txt` -> `html`, and plain text export

## Installation

```bash
pip install -r requirements.txt
```

For audio/video conversions, install `ffmpeg` (e.g. `brew install ffmpeg` on macOS).

## Usage

### CLI (`osuc_cli.py`)

```bash
# Convert an image
python3 osuc_cli.py photo.png --to jpg

# Remove background only (outputs photo_nobg.png)
python3 osuc_cli.py photo.jpg --remove-bg

# Remove background and convert to webp
python3 osuc_cli.py photo.jpg --to webp --remove-bg

# Convert JSON to CSV
python3 osuc_cli.py data.json --to csv
```

### GUI (`osuc_gui.py`)

```bash
python3 osuc_gui.py
```
