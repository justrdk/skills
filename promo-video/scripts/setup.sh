#!/usr/bin/env bash
# One-time setup (idempotent): Python 3.12 venv with the render/audio/TTS/verification packages.
# Lives outside the repo and outside the session scratchpad so it survives between sessions (~450 MB).
set -e
VENV="${MV_VENV:-$HOME/.cache/promo-video/venv}"
PKGS="imageio-ffmpeg numpy pillow opencv-python-headless scipy edge-tts resvg-py faster-whisper"
if [ ! -x "$VENV/bin/python" ]; then
  mkdir -p "$(dirname "$VENV")"
  if command -v uv >/dev/null; then uv venv -q --python 3.12 "$VENV"; else python3 -m venv "$VENV"; fi
fi
if command -v uv >/dev/null; then uv pip install -q --python "$VENV/bin/python" $PKGS
else "$VENV/bin/pip" install -q $PKGS; fi
"$VENV/bin/python" -c "import imageio_ffmpeg, numpy, PIL, cv2, scipy, edge_tts, resvg_py; print('ok', imageio_ffmpeg.get_ffmpeg_exe())"
