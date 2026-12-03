"""Colle le flacon net de l'image GPT Image 2 (alignée) sur le vrai plan cuisine MYBEET (images 7012-7065), en suivant
le fondu depuis le noir (gain par couleur) et le léger mouvement de caméra (ECC). Sortie sans perte."""
import cv2, numpy as np, subprocess, json
F = np.load('v07_7005_7070.npy', mmap_mode='r'); N0 = 7005; REF = 7050; A, B = 7012, 7065
v = np.asarray(F[REF - N0]).astype(np.float32)
g = cv2.resize(cv2.imread('sorties/kie_7050.png'), (1080, 1920), interpolation=cv2.INTER_AREA).astype(np.float32)
W = np.load('W_gpt.npy')
gw = cv2.warpAffine(g, W, (1080, 1920), flags=cv2.INTER_LANCZOS4 + cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
# masque : les deux flacons (ancien collé + nouveau) et l'ombre de contact
zy0, zy1, zx0, zx1 = 1290, 1660, 840, 1080
d = np.abs(cv2.GaussianBlur(v, (0, 0), 2) - cv2.GaussianBlur(gw, (0, 0), 2)).max(-1)
m = np.zeros((1920, 1080), np.uint8); m[zy0:zy1, zx0:zx1] = (d[zy0:zy1, zx0:zx1] > 18)
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
n_, lab, st, _ = cv2.connectedComponentsWithStats(m, 8); i = 1 + np.argmax(st[1:, 4]); m = (lab == i).astype(np.uint8)
cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); m = np.zeros_like(m); cv2.drawContours(m, cs, -1, 1, -1)   # trous bouchés
m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
al = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 3)
x, y, w, h = cv2.boundingRect(m); print('zone collée', x, y, x + w, y + h, int(m.sum()), 'px')
# couleurs de l'image GPT calées sur la vraie image dans un anneau autour du masque
ring = (cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (81, 81))) > 0) & (m == 0)
ring[:zy0 - 40] = False
go = []
for c in range(3):
    a_, b_ = gw[..., c][ring], v[..., c][ring]
    gn = float(np.clip(b_.std() / max(a_.std(), 1e-3), 0.85, 1.15)); of = float(b_.mean() - gn * a_.mean()); go.append((gn, of))
print('calage couleur', [(round(a, 3), round(b, 1)) for a, b in go])
gc = np.stack([gw[..., c] * go[c][0] + go[c][1] for c in range(3)], -1)
cv2.imwrite('masque_flacon.png', (al * 255).astype(np.uint8))
# mouvement et fondu de chaque image par rapport à l'image de référence
Y0, Y1, X0, X1 = 1150, 1800, 650, 1080
mk = np.zeros((1920, 1080), np.uint8); mk[Y0:Y1, X0:X1] = 255; mk[cv2.dilate(m, np.ones((31, 31), np.uint8)) > 0] = 0
gref = cv2.GaussianBlur(cv2.cvtColor(v, cv2.COLOR_BGR2GRAY), (0, 0), 1.5)
wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', '30', '-i', '-',
                       '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', '-pix_fmt', 'yuv444p', 'plan_7012_7065.mp4'], stdin=subprocess.PIPE)
# 1) mouvement mesuré sur toutes les images assez claires (ECC affine, insensible au fondu), 2) lissé sur le temps
#    (polynôme de degré 3), ce qui donne aussi le mouvement des images trop sombres du début (pas de saut en sortie du noir)
mes = {}
for n in range(A, B + 1):
    f = np.asarray(F[n - N0]).astype(np.float32)
    gf = cv2.GaussianBlur(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (0, 0), 1.5)
    if gf[mk > 0].mean() < 8: continue
    Wn = np.eye(2, 3, dtype=np.float32)
    try:
        cc, Wn = cv2.findTransformECC(gref, gf, Wn, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), mk, 5)
        if cc > 0.95: mes[n] = (Wn.ravel(), cc)
    except cv2.error: pass
ns = np.array(sorted(mes)); P = np.stack([mes[k][0] for k in ns]); wt = np.array([mes[k][1] for k in ns])
# mesure de chaque image, les images trop sombres prennent la 1re mesure, puis moyenne glissante sur 5 images
toutes = np.array([mes[min(max(k, ns.min()), ns.max())][0] if k in mes or k < ns.min() or k > ns.max() else
                   mes[ns[np.argmin(np.abs(ns - k))]][0] for k in range(A, B + 1)])
pad = np.concatenate([toutes[:1].repeat(2, 0), toutes, toutes[-1:].repeat(2, 0)])
liss = np.stack([pad[i:i + 5].mean(0) for i in range(len(toutes))])
lisse = lambda n: liss[n - A].astype(np.float32).reshape(2, 3)
C0 = np.array([950, 1460, 1], np.float32)   # centre du flacon
res = np.array([np.abs(lisse(k) @ C0 - mes[k][0].reshape(2, 3) @ C0).max() for k in ns])
print('déplacement au flacon (mesuré) :', [(int(k), *(mes[k][0].reshape(2, 3) @ C0 - C0[:2]).round(1)) for k in ns[::8]])
print('mesurées', len(ns), 'de', ns.min(), 'à', ns.max(), '; écart mesure/lissé (px) max', res.max().round(2), 'moyen', res.mean().round(2))
journal = []
for n in range(A, B + 1):
    f = np.asarray(F[n - N0]).astype(np.float32)
    Wn = lisse(n)
    vr = cv2.warpAffine(v, Wn, (1080, 1920), flags=cv2.INTER_LINEAR)
    gain = [float(np.median(f[..., c][ring & (vr[..., c] > 30)]) / max(np.median(vr[..., c][ring & (vr[..., c] > 30)]), 1)) for c in range(3)]
    pg = cv2.warpAffine(gc, Wn, (1080, 1920), flags=cv2.INTER_LANCZOS4) * np.array(gain, np.float32)
    an = cv2.warpAffine(al, Wn, (1080, 1920), flags=cv2.INTER_LINEAR)[..., None]
    out = np.clip(f * (1 - an) + pg * an + 0.5, 0, 255).astype(np.uint8)
    wr.stdin.write(out.tobytes())
    journal.append((n, round(float(Wn[0, 2]), 2), round(float(Wn[1, 2]), 2), round(float(Wn[0, 0]), 4), [round(x, 3) for x in gain]))
    if n in (7013, 7016, 7020, 7024, 7030, 7050, 7065): cv2.imwrite(f'colle_{n}.png', out)
wr.stdin.close(); wr.wait()
for j in journal[::6] + [journal[-1]]: print(j)
