#!/usr/bin/env bash
set -e

echo "Installing OSUC (Open Source Universal Converter)..."
python3 -m pip install --user -e .
echo ""
echo "Done! You can now run:"
echo "  osuc /path/to/file.mov to output.mp4"
echo "  osuc /path/to/image.png --remove-bg"
