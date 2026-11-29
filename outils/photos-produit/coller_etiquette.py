"""Remet l'étiquette nette de la 1re image d'un clip sur toutes les images (suivi affine ECC de la zone, fondu doux).
Pour les clips animés où le personnage bouge mais où le petit texte de l'étiquette se déforme.
Usage : coller_etiquette.py entree.mp4 sortie.mp4 nb_images fps x0 y0 x1 y1 [image_nette.png]   (zone = étiquette sur la 1re image ;
image_nette : l'image d'origine du clip, plus nette, recalée sur la 1re image et collée à sa place)"""
import sys, subprocess, numpy as np, cv2
E, S, nb, fps = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]; x0, y0, x1, y1 = map(int, sys.argv[5:9])
cap = cv2.VideoCapture(E); fr = []
while len(fr) < nb:
    ok, f = cap.read()
    if not ok: break
    fr.append(f)
H, W = fr[0].shape[:2]; ref = fr[0]
T = cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY).astype(np.float32)
import os
mz = np.zeros((H, W), np.uint8); mz[y0:y1, x0:x1] = 1
POLY = os.environ.get('POLY')  # zone en polygone 'x,y;x,y;...' (sinon le rectangle)
if POLY:
    pts = np.array([[int(v) for v in q.split(',')] for q in POLY.split(';')], np.int32); mz[:] = 0; cv2.fillPoly(mz, [pts], 1)
if len(sys.argv) > 9:
    net = cv2.resize(cv2.imread(sys.argv[9]), (W, H), interpolation=cv2.INTER_LANCZOS4)
    B = np.eye(2, 3, dtype=np.float32)
    cc0, B = cv2.findTransformECC(T, cv2.cvtColor(net, cv2.COLOR_BGR2GRAY).astype(np.float32), B, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-6), mz, 5)
    net = cv2.warpAffine(net, B, (W, H), flags=cv2.INTER_LANCZOS4 + cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    z = mz.astype(bool); net[z] = (net[z] - net[z].mean(0)) * (ref[z].astype(np.float32).std(0) / (net[z].std(0) + 1e-6)) + ref[z].astype(np.float32).mean(0)
    ref = net.clip(0, 255).astype(np.uint8); print('image nette recalée, corrélation %.2f' % cc0)
m = np.zeros((H, W), np.float32); m[y0 + 6:y1 - 6, x0 + 6:x1 - 6] = 1
if POLY: m = cv2.erode(mz.astype(np.float32), np.ones((13, 13), np.uint8))
m = cv2.GaussianBlur(m, (0, 0), 5)
w = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', fps, '-i', '-',
                      '-c:v', 'libx264', '-crf', '12', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', S], stdin=subprocess.PIPE)
A = np.eye(2, 3, dtype=np.float32); scores = []
for i, f in enumerate(fr):
    if i:
        G = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32)
        try:
            cc, A = cv2.findTransformECC(T, G, A, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-5), mz, 5)
        except cv2.error:
            cc = -1
        scores.append(cc)
    Ai = A  # T(x) ≈ G(A x) : on envoie la référence dans l'image courante par l'inverse
    Ainv = cv2.invertAffineTransform(Ai)
    rw = cv2.warpAffine(ref, Ainv, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    mw = cv2.warpAffine(m, Ainv, (W, H), flags=cv2.INTER_LINEAR)[..., None]
    o = f.astype(np.float32) * (1 - mw) + rw.astype(np.float32) * mw
    w.stdin.write(o.clip(0, 255).astype(np.uint8).tobytes())
w.stdin.close(); w.wait()
print('suivi : corrélation min %.2f moy %.2f' % (min(scores), sum(scores) / len(scores)))
