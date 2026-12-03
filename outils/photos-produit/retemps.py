"""Cale un plan animé par IA (Kling, Higgsfield… souvent 24 i/s, durée entière en secondes) sur la longueur exacte d'un plan
de la vidéo (N images à 30 i/s) : images intermédiaires par flux optique (DIS), sans doublon ni fondu.
Usage : python3 retemps.py <plan_ia.mp4> <sortie.mp4> <N> [--taille 720x1280] [--couleur image_ref.png]
- Toute la durée du plan IA est étalée (ou resserrée) sur N images : 6 s -> 7,17 s = vitesse 0,84 (à peine visible).
- --taille : taille de sortie (le plan IA est d'abord mis à cette taille, lanczos) ; passer ensuite l'IA de netteté
  (outils/ia-nettete/agrandir_rapide.py --sans-perte) pour avoir le même grain que le reste de la vidéo.
- --couleur : moyenne et contraste par canal recalés sur une image de référence (ex. l'image Kie validée du plan).
- Sortie SANS PERTE (qp 0, yuv444p), sans son."""
import sys, subprocess, numpy as np, cv2
E, S, N = sys.argv[1], sys.argv[2], int(sys.argv[3])
W, H = map(int, sys.argv[sys.argv.index('--taille') + 1].split('x')) if '--taille' in sys.argv else (None, None)
pr = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', E],
                    capture_output=True, text=True).stdout.strip().split(',')
w0, h0 = int(pr[0]), int(pr[1]); W, H = (W or w0), (H or h0)
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', E, '-vf', f'scale={W}:{H}:flags=lanczos', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                     capture_output=True).stdout
F = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3); M = len(F); print(M, 'images IA ->', N, 'images')
if '--couleur' in sys.argv:
    ref = cv2.cvtColor(cv2.imread(sys.argv[sys.argv.index('--couleur') + 1]), cv2.COLOR_BGR2RGB).astype(np.float32)
    mo, so = F.reshape(-1, 3).astype(np.float32).mean(0), F.reshape(-1, 3).astype(np.float32).std(0)
    mr, sr = ref.reshape(-1, 3).mean(0), ref.reshape(-1, 3).std(0)
    F = np.clip((F.astype(np.float32) - mo) / so * sr + mr, 0, 255).astype(np.uint8)
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
cache = {}
def flux(i):
    if i not in cache:
        a, b = cv2.cvtColor(F[i], cv2.COLOR_RGB2GRAY), cv2.cvtColor(F[i + 1], cv2.COLOR_RGB2GRAY)
        cache[i] = (dis.calc(a, b, None), dis.calc(b, a, None))
    return cache[i]
def entre(i, t):  # image au temps i + t (0 <= t < 1) : les deux voisines déplacées vers ce temps puis mélangées
    if t < 1e-3: return F[i]
    fab, fba = flux(i)
    A = cv2.remap(F[i], gx + fba[..., 0] * t, gy + fba[..., 1] * t, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    B = cv2.remap(F[i + 1], gx + fab[..., 0] * (1 - t), gy + fab[..., 1] * (1 - t), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return (A.astype(np.float32) * (1 - t) + B.astype(np.float32) * t).astype(np.uint8)
wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                       '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', '-pix_fmt', 'yuv444p', S], stdin=subprocess.PIPE)
for k in range(N):
    p = k * (M - 1) / max(1, N - 1); i = min(int(p), M - 2); wr.stdin.write(np.ascontiguousarray(entre(i, p - i)).tobytes())
wr.stdin.close(); wr.wait(); print('écrit :', S)
