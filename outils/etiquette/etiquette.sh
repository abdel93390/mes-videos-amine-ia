#!/usr/bin/env bash
# Étiquette du produit de l élève collée sur le pot concurrent, lettres effacées, texte de bouton changé (voir LISEZMOI.md).
# Usage : bash etiquette.sh <config.json> <suivi.mp4> <entree.mp4:sortie.mp4> [...]
set -e
ICI="$(cd "$(dirname "$0")" && pwd)"
C="${VOIX_GRATUITE_CACHE:-$HOME/.cache/voix-gratuite}"
[ -x "$C/sep/bin/python" ] || bash "$ICI/../voix-gratuite/installer.sh" sep
exec "$C/sep/bin/python" "$ICI/etiquette.py" "$@"
