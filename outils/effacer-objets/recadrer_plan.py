"""recadrer_plan.py base.mp4 sortie_dir plans.json : recadrage animé qui sort le décor (vrais pixels, sans remplissage).
Plan : {"images":[a,b], "cadres":{"image relative":[x0,y0,largeur]}} -> sortie_dir/nom/%05d.png"""
import sys, json, os, shutil, cv2, numpy as np
base, out, cfg = sys.argv[1:4]
for nom, p in json.load(open(cfg)).items():
    if 'cadres' not in p: continue
    a, b = p['images']; d = f'{out}/{nom}'; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    k = sorted(int(x) for x in p['cadres']); v = np.float32([p['cadres'][str(x)] for x in k])
    c = cv2.VideoCapture(base); c.set(cv2.CAP_PROP_POS_FRAMES, 0); i = 0
    while i <= b:
        ok, f = c.read()
        if not ok: break
        if i >= a:
            x0, y0, w = [float(np.interp(i-a, k, v[:, j])) for j in range(3)]
            H, W = f.shape[:2]; s = W / w
            M = np.float32([[s, 0, -x0*s], [0, s, -y0*s]])
            cv2.imwrite(f'{d}/{i-a:05d}.png', cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE))
        i += 1
    print(nom, i - a, 'images OK')
