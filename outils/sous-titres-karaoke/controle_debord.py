"""Contrôle du karaoké (karaoke_fini.py), avant de rendre : pour chaque mot : combien de pixels clairs de sa boîte sont HORS du fond sombre (ils seraient teintés en rose
sans la limite). Lit la finie aux instants du milieu de chaque mot. Usage : controle_debord.py <finie> <plan.json> <n0> <n1>"""
import json, sys, subprocess, numpy as np, cv2
V, PL, n0, n1 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
P = json.load(open(PL)); fps = P['fps']; W, H = 1080, 1920; LUM = np.array([.299, .587, .114], np.float32)
def dans_fond(out, x0, y0, x1, y1, m=40):
    X0, Y0, X1, Y1 = max(0, x0 - m), max(0, y0 - m), min(W, x1 + m), min(H, y1 + m)
    sombre = ((out[Y0:Y1, X0:X1].astype(np.float32) @ LUM) < 75).astype(np.uint8)
    k, lab, st, _ = cv2.connectedComponentsWithStats(sombre, connectivity=8)
    grands = [i for i in range(1, k) if st[i, 4] >= 3000]
    if not grands: return np.zeros((y1 - y0, x1 - x0), bool)
    fond = np.isin(lab, grands)
    k2, lab2, _, _ = cv2.connectedComponentsWithStats((~fond).astype(np.uint8), connectivity=4)
    bord = np.unique(np.concatenate([lab2[0], lab2[-1], lab2[:, 0], lab2[:, -1]]))
    return (fond | ((lab2 > 0) & ~np.isin(lab2, bord)))[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0]
mots = []
for s in P['sous_titres']:
    for m in s['mots']:
        k = int(round((m['t0'] + m['t1']) / 2 * fps))
        if n0 <= k < n1: mots.append((k, m['boite'], s.get('texte_voix', '')))
want = {}
for k, b, t in mots: want.setdefault(k, []).append((b, t))
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', V, '-vf', f"select='between(n\\,{n0}\\,{n1 - 1})'", '-vsync', '0', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
n = n0; nb = 0
while n < n1:
    raw = p.stdout.read(W * H * 3)
    if len(raw) < W * H * 3: break
    if n in want:
        f = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
        for (x0, y0, x1, y1), t in want[n]:
            x0, y0, x1, y1 = max(0, x0 - 3), max(0, y0 - 4), min(W, x1 + 5), min(H, y1 + 6)
            reg = f[y0:y1, x0:x1].astype(np.float32); clair = (reg @ LUM) > 110
            hors = int((clair & ~dans_fond(f, x0, y0, x1, y1)).sum()); dedans = int((clair & dans_fond(f, x0, y0, x1, y1)).sum())
            if hors > 150: nb += 1; print(f'image {n} ({n / fps:.1f} s) mot {x0},{y0},{x1},{y1} : {hors} px clairs hors du fond, {dedans} dedans — « {t} »')
    n += 1
print('mots qui débordent :', nb, 'sur', len(mots))
