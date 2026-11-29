"""Planche : images toutes les 3 (24 i/s) des nb premières images du clip, recadrées sur x0,y0,x1,y1. Usage : verif_zone.py sortie.jpg clip.mp4 nb x0 y0 x1 y1"""
import sys, numpy as np, cv2
o, c, nb = sys.argv[1], sys.argv[2], int(sys.argv[3]); x0, y0, x1, y1 = map(int, sys.argv[4:8])
cap = cv2.VideoCapture(c); v = []; i = 0
while i < nb:
    ok, f = cap.read()
    if not ok: break
    if i % 3 == 0:
        z = f[y0:y1, x0:x1]; z = cv2.resize(z, (int(320 * z.shape[1] / z.shape[0]), 320))
        cv2.putText(z, str(i), (5, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2); v.append(z)
    i += 1
rows = [np.hstack(v[k:k + 8] + [np.zeros_like(v[0])] * (8 - len(v[k:k + 8]))) for k in range(0, len(v), 8)]
cv2.imwrite(o, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])
