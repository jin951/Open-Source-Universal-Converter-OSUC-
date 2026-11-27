#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

echo "Installing OSUC CLI..."
python3 -m pip install --user -e . 2>/dev/null || python3 -m pip install --user --break-system-packages -e .

USER_BIN="$(python3 -m site --user-base)/bin"
if [[ ":$PATH:" != *":$USER_BIN:"* ]]; then
  echo "export PATH=\"$USER_BIN:\$PATH\"" >> "$HOME/.zshrc"
  export PATH="$USER_BIN:$PATH"
fi

echo ""
echo "✅ OSUC CLI installed!"
echo "Try: osuc /path/to/file.mov to output.mp4"
read -p "Press Enter to close..."
