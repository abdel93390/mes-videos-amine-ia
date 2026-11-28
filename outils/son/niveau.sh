#!/usr/bin/env bash
# Met le son d'une vidéo finie au niveau des réseaux (Instagram, Facebook, TikTok) sans toucher à l'image.
# Usage : bash niveau.sh <entree.mp4> <sortie.mp4> [cible_LUFS, défaut -14]
# Méthode : gain CONSTANT (même gain sur voix, musique, oiseaux, silences) + limiteur de crêtes rapide.
# L'équilibre voix / fond reste celui du montage ; seules les crêtes trop fortes sont rabotées.
# Pas de loudnorm en mode dynamique : sur MB1470 il remontait les passages calmes jusqu'à +14 dB contre +6,7 dB pour les voix.
set -e
E="$1"; S="$2"; C="${3:--14}"
[ -f "$E" ] && [ -n "$S" ] || { echo "usage : bash niveau.sh <entree.mp4> <sortie.mp4> [cible_LUFS]"; exit 1; }
mesure(){ ffmpeg -nostats -hide_banner -i "$1" -map 0:a:0 -af ebur128=peak=true -f null - 2>&1 | awk '/Summary/{s=1} s&&/ I:/{i=$2} s&&/Peak:/{p=$2} END{print i, p}'; }
read I P <<< "$(mesure "$E")"
G=$(python3 -c "print(round($C-($I),2))")
echo "avant : $I LUFS, crête vraie $P dB  →  gain constant $G dB"
# 192 kHz pendant le limiteur : rattrape les crêtes entre deux échantillons (crête vraie) ; latency=1 garde le son calé sur l'image.
ffmpeg -v error -y -i "$E" -map 0:v? -map 0:a:0 -c:v copy \
  -af "aresample=192000,volume=${G}dB,alimiter=limit=0.8:attack=5:release=80:asc=1:level=0:latency=1,aresample=48000" \
  -c:a aac -b:a 192k -movflags +faststart "$S"
read I2 P2 <<< "$(mesure "$S")"
echo "après : $I2 LUFS, crête vraie $P2 dB (viser $C ±0,5 LUFS et une crête sous -1 dB)"
python3 - "$E" "$S" <<'PY'
import subprocess,sys,numpy as np
def rd(p):
    b=subprocess.run(['ffmpeg','-v','error','-i',p,'-map','0:a:0','-f','s16le','-ac','1','-ar','16000','-'],capture_output=True).stdout
    return np.frombuffer(b,np.int16)/32768
a,b=rd(sys.argv[1]),rd(sys.argv[2]);n=min(len(a),len(b));k=n//8000
ra=np.sqrt((a[:k*8000].reshape(k,8000)**2).mean(1));rb=np.sqrt((b[:k*8000].reshape(k,8000)**2).mean(1))
m=ra>10**(-45/20);d=20*np.log10(rb[m]/ra[m])
print(f"contrôle : gain par demi-seconde médiane {np.median(d):.1f} dB, écart 5 %-95 % {np.percentile(d,5):.1f} à {np.percentile(d,95):.1f} dB ; échantillons saturés : {int((np.abs(b)>=0.9999).sum())}")
PY
