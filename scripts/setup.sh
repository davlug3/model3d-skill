#!/usr/bin/env bash
# Headless Blender (bpy) in ~/.model3d. Linux/WSL/Colab x86_64. Not Termux.
set -euo pipefail
command -v uv >/dev/null || { curl -LsSf https://astral.sh/uv/install.sh | sh; export PATH="$HOME/.local/bin:$PATH"; }
uv venv -p 3.11 "$HOME/.model3d"
uv pip install --python "$HOME/.model3d/bin/python" bpy==4.2.0 pillow
"$HOME/.model3d/bin/python" -c "import bpy; print('Blender', bpy.app.version_string)"
