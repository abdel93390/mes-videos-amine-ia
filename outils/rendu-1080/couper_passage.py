#!/usr/bin/env python3
"""Enlève un passage (des images a à b comprises) d'une vidéo finie, SANS recompresser le reste.

  python3 outils/rendu-1080/couper_passage.py finie.mp4 a b sortie.mp4 [--crf 18] [--fondu 0.08]

- a, b : numéros d'image (la 1re image enlevée et la dernière). Pour couper un plan entier, prendre ses images de coupe
  (a = 1re image du plan, b = dernière) : sinon il reste un petit bout du plan, vu comme un flash.
- Image : seul le morceau entre les 2 images clés autour de la coupe est réencodé ; le début et la fin sont recopiés tels quels.
- Son : coupé aux mêmes instants, avec un fondu enchaîné court (--fondu, en secondes) centré sur la coupe : pas de clic,
  et le son reste calé sur l'image après la coupe (le fondu prend la moitié de chaque côté).
Vérifié le 03/12/2026 (MYBEET v08 -> v09, plan du téléphone 2666-2752 enlevé)."""
import argparse, json, os, subprocess, tempfile, numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('fin'); ap.add_argument('a', type=int); ap.add_argument('b', type=int); ap.add_argument('sortie')
ap.add_argument('--crf', default='18'); ap.add_argument('--fondu', type=float, default=0.08)
A = ap.parse_args()
s = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-count_packets', '-show_entries', 'stream=width,height,r_frame_rate,nb_read_packets',
                               '-of', 'json', A.fin], capture_output=True, text=True).stdout)['streams'][0]
W, H = s['width'], s['height']; num, den = map(int, s['r_frame_rate'].split('/')); fps = num / den; N = int(s['nb_read_packets'])
assert 0 < A.a <= A.b < N - 1, 'passage hors de la vidéo'
T1 = W * H * 3 // 2
cles = [round(float(t.strip(',').split(',')[0]) * fps) for t in subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-skip_frame', 'nokey',
        '-show_entries', 'frame=pts_time', '-of', 'csv=p=0', A.fin], capture_output=True, text=True).stdout.split() if t.strip(',')]
k1 = max(k for k in cles if k <= A.a); suiv = [k for k in cles if k > A.b]; k2 = min(suiv) if suiv else None
print(f'passage enlevé {A.a}-{A.b} ({A.b - A.a + 1} images, {(A.b - A.a + 1) / fps:.2f} s) ; morceau réencodé {k1}-{k2 - 1 if k2 else "fin"} ({(k2 or N) - k1 - (A.b - A.a + 1)} images gardées)')
T = tempfile.mkdtemp(dir=os.path.dirname(os.path.abspath(A.sortie)))
sel = f"between(n\\,{k1}\\,{k2 - 1})" if k2 else f"gte(n\\,{k1})"
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', A.fin, '-vf', f"select='{sel}'", '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-'],
                     capture_output=True).stdout
M = np.frombuffer(raw, np.uint8).reshape(-1, T1)
assert len(M) == (k2 or N) - k1, f'{len(M)} images lues au lieu de {(k2 or N) - k1}'
garde = np.concatenate([M[:A.a - k1], M[A.b - k1 + 1:]])
if len(garde):  # rien à réencoder quand la coupe tombe pile sur deux images clés (coupe de plan)
  wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-s', f'{W}x{H}', '-r', f'{num}/{den}', '-i', '-',
                       '-c:v', 'libx264', '-profile:v', 'high', '-crf', A.crf, '-preset', 'medium', '-pix_fmt', 'yuv420p', f'{T}/milieu.mp4'], stdin=subprocess.PIPE)
  for f in garde: wr.stdin.write(f.tobytes())
  wr.stdin.close(); wr.wait()
coupes = [str(k1)] + ([str(k2)] if k2 else [])
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', A.fin, '-map', '0:v', '-c', 'copy', '-f', 'segment', '-segment_frames', ','.join(coupes),
                '-reset_timestamps', '1', f'{T}/part%d.mp4'], check=True)
morceaux = [f'{T}/part0.mp4'] + ([f'{T}/milieu.mp4'] if len(garde) else []) + ([f'{T}/part2.mp4'] if k2 else [])
if k1 == 0: morceaux = morceaux[1:]
for m in morceaux: subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', m, '-c', 'copy', '-bsf:v', 'h264_mp4toannexb', '-f', 'mpegts', m + '.ts'], check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'concat:' + '|'.join(m + '.ts' for m in morceaux), '-c', 'copy', f'{T}/image.mp4'], check=True)
# son : [0, a + d/2] et [b+1 - d/2, fin], fondu enchaîné de d secondes -> même durée que l'image
ta, tb, d = A.a / fps, (A.b + 1) / fps, A.fondu
n_out = N - (A.b - A.a + 1)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', A.fin, '-i', f'{T}/image.mp4', '-filter_complex',
                f"[0:a]atrim=0:{ta + d / 2:.6f},asetpts=PTS-STARTPTS[x];[0:a]atrim=start={tb - d / 2:.6f},asetpts=PTS-STARTPTS[y];"
                f"[x][y]acrossfade=d={d:.6f}:c1=tri:c2=tri[son]",
                '-map', '1:v', '-map', '[son]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', f'{n_out / fps:.6f}', '-movflags', '+faststart', A.sortie], check=True)
n = subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v', '-show_entries', 'stream=nb_read_frames', '-of', 'csv=p=0', A.sortie],
                   capture_output=True, text=True).stdout.strip()
subprocess.run(['rm', '-rf', T])
print(f'écrit : {A.sortie} | {n} images (attendu {n_out})')
