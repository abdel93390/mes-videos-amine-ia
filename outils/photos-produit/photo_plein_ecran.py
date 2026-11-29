"""Remplace des plans par une photo en plein écran 1080x1920 (photo agrandie pour couvrir l'écran, centrée), avec un zoom lent.
Usage : python3 photo_plein_ecran.py entree.mp4 sortie.mp4 photo.png "a-b:z0:z1,c-d:z0:z1,..." [--cx 0.5]"""
import sys, subprocess, numpy as np, cv2
E, S, P, plans = sys.argv[1:5]; cx = float(sys.argv[sys.argv.index('--cx') + 1]) if '--cx' in sys.argv else 0.5
W, H = 1080, 1920; ph = cv2.imread(P)[:, :, ::-1]; ph_h, ph_w = ph.shape[:2]
R = {}
for p in plans.split(','):
    r, z0, z1 = p.split(':'); a, b = map(int, r.split('-'))
    for k in range(a, b + 1): R[k] = float(z0) + (float(z1) - float(z0)) * (k - a) / max(1, b - a)
def image(z):
    s = max(W / ph_w, H / ph_h) * z; w, h = W / s, H / s  # morceau de la photo à montrer
    x0 = min(max(0, cx * ph_w - w / 2), ph_w - w); y0 = (ph_h - h) / 2
    M = np.float32([[s, 0, -x0 * s], [0, s, -y0 * s]])
    return cv2.warpAffine(ph, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
r = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', E, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
w = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                      '-c:v', 'libx264', '-crf', '12', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', S], stdin=subprocess.PIPE)
k = 0
while True:
    x = r.stdout.read(W * H * 3)
    if len(x) < W * H * 3: break
    w.stdin.write(np.ascontiguousarray(image(R[k])).tobytes() if k in R else x); k += 1
w.stdin.close(); w.wait(); print(k, 'images,', len(R), 'remplacées')
