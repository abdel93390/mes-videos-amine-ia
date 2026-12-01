"""Fondu d'entrée d'un plan : sur les images où le flacon d'origine apparaît en transparence (avant que l'étiquette
soit posée), refait le fondu avec l'image propre : (1-a) x image d'avant le fondu + a x image d'après (étiquette posée),
a mesuré sur chaque image. FB1464 : images 4238-4240 (ghost « MyBeet » du plan 4240, trait gris sur 4240).
Usage : python3 fondu_flacon.py <entree.mp4> <sortie.mp4> --avant 4237 --apres 4241 --zone x0,y0,x1,y1"""
import argparse, subprocess, numpy as np
import scipy.ndimage as nd
P = argparse.ArgumentParser(); P.add_argument('entree'); P.add_argument('sortie')
P.add_argument('--avant', type=int, default=4237); P.add_argument('--apres', type=int, default=4241)
P.add_argument('--zone', default='425,385,645,705'); A = P.parse_args()
W, H = 1080, 1920; x0, y0, x1, y1 = map(int, A.zone.split(','))
lect = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', A.entree, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
ecr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '24', '-i', '-',
                        '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', '-pix_fmt', 'yuv444p', A.sortie], stdin=subprocess.PIPE)
n = 0; tampon = []; avant = None
while len(buf := lect.stdout.read(W * H * 3)) == W * H * 3:
    if n == A.avant: avant = np.frombuffer(buf, np.uint8).reshape(H, W, 3)[y0:y1, x0:x1].astype(np.float32)
    if A.avant < n <= A.apres:
        tampon.append(np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy())
        if n == A.apres:
            apres = tampon[-1][y0:y1, x0:x1].astype(np.float32); d = apres - avant
            m = np.abs(d).mean(-1) > 25                      # là où le flacon entre
            zone = nd.gaussian_filter(nd.binary_dilation(m, iterations=4).astype(np.float32), 2)[..., None]
            for k, img in enumerate(tampon[:-1]):            # toutes les images du fondu jusqu à « après » (exclue)
                f = img[y0:y1, x0:x1].astype(np.float32)
                a = float(np.clip(np.median(((f - avant) / np.where(np.abs(d) < 1, 1, d))[m & (np.abs(d).min(-1) > 40)]), 0, 1))
                neuf = avant + a * d
                img[y0:y1, x0:x1] = np.clip(f * (1 - zone) + neuf * zone + 0.5, 0, 255).astype(np.uint8)
                print(f'image {A.avant + 1 + k} : fondu {a:.2f} refait')
            for img in tampon: ecr.stdin.write(img.tobytes())
            tampon = []
    else:
        ecr.stdin.write(buf)
    n += 1
ecr.stdin.close(); ecr.wait(); print(f'{A.sortie} : {n} images')
