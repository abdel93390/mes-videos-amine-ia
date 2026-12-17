"""Remplacer un ou deux mots mal dits dans le son d'une vidéo FINIE, sans refaire le mixage ni toucher à la musique.
Cas MYBEET (02/12/2026) : « Betterave ? » / « Betterave. » dits à l'anglaise par ElevenLabs v4.
Usage : python3 remplacer_mot.py <finie.mp4> <reglages.json> <sortie.wav> [--video sortie.mp4]
reglages.json :
  {"retirer": [146.22, 149.14],                       # ancienne voix enlevée entre ces deux instants (choisir des silences)
   "prises": [{"fichier": "richard.mp3", "debut": 146.52,          # où poser la nouvelle prise (secondes de la finie)
               "ancien": [146.86, 147.36], "nouveau": [0.34, 1.08]}]}  # partie parlée de l'ancien mot / de la prise : même niveau
1. sépare voix / musique sur le passage seulement (demucs sur la machine, 0 €) ;
2. retire l'ancienne voix entre les deux instants (la musique reste celle de la finie, à l'échantillon près) ;
3. pose chaque prise au même niveau que l'ancien mot, puis limiteur doux sur le passage (crête = celle d'origine) ;
4. hors du passage, le son est exactement celui de la finie. --video : la vidéo avec le nouveau son (image recopiée, AAC 256k).
Installation : bash outils/voix-gratuite/installer.sh sep (python : ~/.cache/voix-gratuite/sep/bin/python).
Vérifier ensuite la langue entendue : Groq SANS imposer la langue (voir outils/voix-expressives/ecoute_langue.py)."""
import argparse, json, os, subprocess, sys, tempfile, numpy as np, soundfile as sf
from scipy.ndimage import minimum_filter1d, uniform_filter1d
P = argparse.ArgumentParser(); P.add_argument('finie'); P.add_argument('reglages'); P.add_argument('sortie'); P.add_argument('--video', default='')
A = P.parse_args(); R = json.load(open(A.reglages)); D = os.path.dirname(os.path.abspath(A.reglages))
tmp = tempfile.mkdtemp(); full = os.path.join(tmp, 'full.wav')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', A.finie, '-vn', '-c:a', 'pcm_f32le', full], check=True)
o, sr = sf.read(full, dtype='float32')
if o.ndim == 1: o = o[:, None]
ra, rb = R['retirer']; T0 = max(0.0, ra - 3); T1 = min(len(o) / sr, rb + 3)
sf.write(os.path.join(tmp, 'passage.wav'), o[int(T0 * sr):int(T1 * sr)], sr, subtype='FLOAT')
subprocess.run([sys.executable, '-m', 'demucs', '-n', 'htdemucs', '--two-stems', 'vocals', '-o', tmp, os.path.join(tmp, 'passage.wav')], check=True, stdout=subprocess.DEVNULL)
v48 = os.path.join(tmp, 'v.wav')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(tmp, 'htdemucs', 'passage', 'vocals.wav'), '-af', f'aresample={sr}:resampler=soxr', '-ac', str(o.shape[1]), '-c:a', 'pcm_f32le', v48], check=True)
v, _ = sf.read(v48, dtype='float32'); v = v[:, None] if v.ndim == 1 else v
def parle(x, a, b):  # niveau des parties parlées (trames à moins de 20 dB de la plus forte)
    s = x[int(a * sr):int(b * sr)]; s = s.mean(1) if s.ndim > 1 else s; h = int(0.02 * sr)
    r = np.array([np.sqrt(np.mean(s[k:k + h] ** 2)) for k in range(0, len(s) - h, h)]); r = r[r > r.max() * 0.1]
    return float(np.sqrt(np.mean(r ** 2)))
new = o.copy(); i0 = int(T0 * sr); n = min(len(v), len(o) - i0)
m = np.zeros(n, np.float32); ka, kb = int((ra - T0) * sr), int((rb - T0) * sr); f = int(0.02 * sr)
m[ka:kb] = 1; m[ka:ka + f] = np.linspace(0, 1, f); m[kb - f:kb] = np.linspace(1, 0, f)
new[i0:i0 + n] -= v[:n] * m[:, None]
for p in R['prises']:
    fich = p['fichier'] if os.path.isabs(p['fichier']) else os.path.join(D, p['fichier']); w = os.path.join(tmp, 'prise.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', fich, '-ar', str(sr), '-ac', '1', '-c:a', 'pcm_f32le', w], check=True)
    t, _ = sf.read(w, dtype='float32'); oa, ob = p['ancien']; na, nb = p['nouveau']
    g = parle(v, oa - T0, ob - T0) / parle(t, na, nb); k = int(p['debut'] * sr); t = t[:len(new) - k]
    new[k:k + len(t)] += (t * g)[:, None]
    print(f"{os.path.basename(fich)} : gain {20*np.log10(g):+.1f} dB, posée de {p['debut']:.2f} à {p['debut']+len(t)/sr:.2f} s")
a_, b_ = max(0, int((ra - 0.2) * sr)), int((rb + 0.3) * sr); x = new[a_:b_]; plaf = np.abs(o[int(T0 * sr):int(T1 * sr)]).max()
g = np.minimum(1, plaf / np.maximum(np.abs(x).max(1), 1e-9)); g = minimum_filter1d(g, int(0.006 * sr)); g = uniform_filter1d(g, int(0.004 * sr))
g = np.minimum(g, minimum_filter1d(g, int(0.004 * sr))); new[a_:b_] = np.clip(x * g[:, None], -plaf, plaf)
print(f'limiteur : réduction max {20*np.log10(max(g.min(), 1e-9)):.1f} dB (au-delà de -3 dB, baisser la prise trop forte)')
sf.write(A.sortie, new, sr, subtype='FLOAT')
if A.video:
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', A.finie, '-i', A.sortie, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', A.video], check=True)
    print('vidéo :', A.video)
print('son :', A.sortie)
