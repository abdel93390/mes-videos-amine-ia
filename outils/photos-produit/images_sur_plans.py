"""Remplace des plans par des images (une par plan), en plein écran 1080x1920 avec un léger zoom.
Usage : python3 images_sur_plans.py entree.mp4 sortie.mp4 "image1.png:a-b:z0:z1;image2.png:c-d:z0:z1;..." """
import sys, subprocess, numpy as np, cv2
E, S, spec = sys.argv[1:4]; W, H = 1080, 1920; R = {}; cache = {}
for item in spec.split(';'):
    p, r, z0, z1 = item.split(':'); a, b = map(int, r.split('-'))
    if p not in cache:
        im = cv2.imread(p)[:, :, ::-1]; h, w = im.shape[:2]; s = max(W / w, H / h)
        big = cv2.resize(im, (int(round(w * s * 1.1)), int(round(h * s * 1.1))), interpolation=cv2.INTER_LANCZOS4)  # marge pour le zoom
        big = np.clip(big.astype(np.float32) + 0.5 * (big.astype(np.float32) - cv2.GaussianBlur(big.astype(np.float32), (0, 0), 1.2)), 0, 255).astype(np.uint8)
        cache[p] = big
    for k in range(a, b + 1): R[k] = (p, float(z0) + (float(z1) - float(z0)) * (k - a) / max(1, b - a))
def image(p, z):
    big = cache[p]; bh, bw = big.shape[:2]; s = z / 1.1  # big est 1,1 fois l'écran
    M = np.float32([[s, 0, W / 2 - s * bw / 2], [0, s, H / 2 - s * bh / 2]])
    return cv2.warpAffine(big, M, (W, H), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
r = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', E, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
w = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                      '-c:v', 'libx264', '-crf', '12', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', S], stdin=subprocess.PIPE)
k = 0
while True:
    x = r.stdout.read(W * H * 3)
    if len(x) < W * H * 3: break
    w.stdin.write(np.ascontiguousarray(image(*R[k])).tobytes() if k in R else x); k += 1
w.stdin.close(); w.wait(); print(k, 'images,', len(R), 'remplacées')
