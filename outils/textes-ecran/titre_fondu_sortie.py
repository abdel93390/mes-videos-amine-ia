"""Fondu de SORTIE d'un titre : le titre polonais (DZIEŃ) qui réapparaît pendant le fondu au noir après le titre français
est effacé et remplacé par le titre français au même niveau de lumière (même méthode que titre_fondu.py, côté fin du titre).
Usage : python3 titre_fondu_sortie.py video.mp4 titres.json (--apercu dossier | --plans dossier)
--plans écrit les images corrigées (PNG, numéro d'image) : les recoller dans la vidéo finie (zone du titre seulement) puis
outils/rendu-1080/remplacer_plan.py. Besoin : pip install --user opencv-python-headless (licence Apache 2.0).
titres.json : [{"boite":[x0,y0,x1,y1], "ref": image où le titre français est net, "jusqua": dernière image à regarder}]"""
import sys, os, json, argparse, numpy as np, cv2
p = argparse.ArgumentParser(); p.add_argument('video'); p.add_argument('titres'); p.add_argument('--apercu'); p.add_argument('--plans')
A = p.parse_args(); T = json.load(open(A.titres))
cap = cv2.VideoCapture(A.video)
def lire(k): cap.set(cv2.CAP_PROP_POS_FRAMES, k); return cap.read()[1]
def fond(z, m): return cv2.inpaint(z, cv2.dilate(m.astype(np.uint8), np.ones((7, 7), np.uint8)), 6, cv2.INPAINT_TELEA)
def texte_clair(z, seuil=12):
    g = cv2.cvtColor(z, cv2.COLOR_BGR2GRAY).astype(np.float32); bg = cv2.morphologyEx(g, cv2.MORPH_OPEN, np.ones((25, 25), np.uint8))
    return (g - bg) > seuil
out = []
for t in T:
    x0, y0, x1, y1 = t['boite']; ref = lire(t['ref'])[y0:y1, x0:x1]
    g = cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY)
    n, lb, st, _ = cv2.connectedComponentsWithStats((g > 200).astype(np.uint8))
    m = np.isin(lb, [j for j in range(1, n) if st[j, 4] > 60])
    tout = texte_clair(ref, 15) | cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    bg = fond(ref, tout).astype(np.float32); L = ref.astype(np.float32)
    alpha = np.clip((L - bg).max(2) / np.maximum(255 - bg.max(2), 30), 0, 1)
    alpha[~cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)] = 0
    couleur = np.median(L[m], 0); lettres = alpha > 0.35
    fin_fr = t['ref']
    for k in range(t['ref'], t['jusqua'] + 1):
        z = lire(k)[y0:y1, x0:x1]; tc = texte_clair(z, 40)
        iou = (tc & lettres).sum() / max((tc | lettres).sum(), 1)
        if iou > 0.6 and tc.sum() > 0.7 * lettres.sum(): fin_fr = k
        else: break
    pres = cv2.dilate((alpha > 0.03).astype(np.uint8), np.ones((61, 61), np.uint8)) > 0
    faits = []; forme = None
    for k in range(fin_fr + 1, t['jusqua'] + 1):
        f = lire(k); z = f[y0:y1, x0:x1].copy()
        tc = texte_clair(z, 8); tc = cv2.morphologyEx(tc.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)) > 0
        tc = tc | ((cv2.morphologyEx(cv2.cvtColor(z, cv2.COLOR_BGR2GRAY), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(np.int16)
                    - cv2.cvtColor(z, cv2.COLOR_BGR2GRAY) > 18) & pres)
        if tc.sum() < 30: break  # noir : fini
        # le titre ne bouge pas : la forme du titre polonais, vue nette sur la 1re image du fondu, est effacée sur toutes
        # les suivantes (quand il s'assombrit, le seuil n'en voit plus qu'une partie et des restes passaient)
        if forme is None: forme = cv2.dilate(tc.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        tc = tc | forme
        gz = cv2.cvtColor(z, cv2.COLOR_BGR2GRAY).astype(np.float32)
        b = fond(z, tc).astype(np.float32); gb = cv2.cvtColor(b.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
        niveau = float(np.clip(np.percentile((gz - gb)[tc], 80) / max(np.median(couleur) - np.median(gb[tc]), 30), 0, 1))
        a = (alpha * niveau)[..., None]
        o = f.copy(); o[y0:y1, x0:x1] = np.clip(b * (1 - a) + couleur[None, None, :] * a, 0, 255).astype(np.uint8)
        faits.append((k, f, o, niveau))
    print(f"titre {t['ref']} : français jusqu'à {fin_fr}, fondu de sortie refait {fin_fr + 1}-{faits[-1][0] if faits else '-'} "
          f"(niveaux {[round(x[3], 2) for x in faits]})", flush=True)
    out.append((t, faits))
if A.apercu:
    os.makedirs(A.apercu, exist_ok=True)
    for t, faits in out:
        x0, y0, x1, y1 = t['boite']
        tiles = [np.vstack([f[y0:y1, x0:x1], o[y0:y1, x0:x1], np.full((6, x1 - x0, 3), 255, np.uint8)]) for _, f, o, _ in faits]
        cv2.imwrite(f"{A.apercu}/sortie_{t['ref']}.png", np.vstack([np.hstack(tiles[i:i + 3]) for i in range(0, len(tiles) - len(tiles) % 3, 3)]))
if A.plans:
    os.makedirs(A.plans, exist_ok=True)
    for t, faits in out:
        for k, _, o, _ in faits: cv2.imwrite(f"{A.plans}/{k:06d}.png", o)
