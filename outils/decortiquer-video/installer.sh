#!/usr/bin/env bash
# Installe rea-video (github.com/JuneYaooo/rea-video, licence Apache-2.0 : usage commercial autorisé) dans un venv à part.
# Gratuit, hors ligne. Modèles (son, voix) téléchargés au 1er lancement (~400 Mo, dans ~/.cache/rea-video).
set -e
V=$HOME/.cache/rea-video-venv
VERSION=79840bd201216ffa040a9ac93d4eaf1a0cda0266   # version testée le 12/12/2026
if [ ! -x "$V/bin/rea-video" ]; then
  python3 -m venv "$V"
  "$V/bin/pip" install -q --upgrade pip
  "$V/bin/pip" install -q "rea-video[ocr,asr] @ git+https://github.com/JuneYaooo/rea-video@$VERSION"
  "$V/bin/pip" uninstall -q -y opencv-python 2>/dev/null || true
  "$V/bin/pip" install -q --force-reinstall --no-deps "opencv-python-headless>=4.8,<5"
  "$V/bin/rea-video" prefs lang en >/dev/null
fi
"$V/bin/rea-video" --help >/dev/null && echo "rea-video prêt : $V/bin/rea-video"
