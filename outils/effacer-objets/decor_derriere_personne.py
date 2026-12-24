"""Retirer une décoration derrière une personne (caméra fixe) : SAM2 détoure la personne,
LaMa refait une fois le décor de la zone, recollé partout où la personne n'est pas.
python decor.py base.mp4 sortie_dir plans.json [--plan nom]  -> sortie_dir/nom/%05d.png (images du plan)"""
import sys, json, os, subprocess, shutil, numpy as np, cv2, torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from effacer_objets import Lama, decalage
from sam2.build_sam import build_sam2_video_predictor
torch.set_num_threads(int(os.environ.get('FILS','4')))
PAS = int(os.environ.get('PAS','3'))   # détourage d'une image sur PAS (3x plus rapide), les autres sont interpolées
base, out, cfg = sys.argv[1:4]
P = build_sam2_video_predictor('configs/sam2.1/sam2.1_hiera_t.yaml', os.path.expanduser('~/.cache/sam2/sam2.1_hiera_tiny.pt'), device='cpu')
lama = Lama(os.path.expanduser('~/.cache/effaceur/big-lama.pt'))
for nom, p in json.load(open(cfg)).items():
    a, b = p['images']; d = f'{out}/{nom}'; j = d + '/jpg'
    shutil.rmtree(d, ignore_errors=True); os.makedirs(j)
    subprocess.run(['ffmpeg','-v','error','-i',base,'-vf',f"select='between(n,{a},{b})'",'-vsync','0','-q:v','2','-start_number','0',j+'/%05d.jpg'], check=True)
    subprocess.run(['ffmpeg','-v','error','-i',base,'-vf',f"select='between(n,{a},{b})'",'-vsync','0','-start_number','0',d+'/%05d.png'], check=True)
    n = len(os.listdir(j))
    lire = lambda i: cv2.imread(f'{d}/{i:05d}.png')
    masks = [None]*n
    mf = d + '.masks.npz'
    if os.path.exists(mf) and os.environ.get('REPRENDRE'):
        masks = list(np.unpackbits(np.load(mf)['m'], axis=-1)[..., :cv2.imread(f'{d}/00000.png').shape[1]].astype(bool))
    else:
     js = d + '/jps'; os.makedirs(js)
     for q, i in enumerate(range(0, n, PAS)): os.link(f'{j}/{i:05d}.jpg', f'{js}/{q:05d}.jpg')
     sous = [None]*len(range(0, n, PAS))
     with torch.inference_mode():
        st = P.init_state(video_path=js, offload_video_to_cpu=True)
        for o, obj in enumerate(p['personnes']):
            for k, q in obj.items():
                pts = q.get('pos', []) + q.get('neg', [])
                P.add_new_points_or_box(st, frame_idx=round(int(k)/PAS), obj_id=o+1,
                    points=np.float32(pts) if pts else None,
                    labels=np.int32([1]*len(q.get('pos', []))+[0]*len(q.get('neg', []))) if pts else None,
                    box=np.float32(q['box']) if 'box' in q else None)
        prem = min(round(int(k)/PAS) for o in p['personnes'] for k in o)
        for f, ids, logits in P.propagate_in_video(st):
            sous[f] = (logits > 0).any(0)[0].numpy()
        if prem > 0:
            for f, ids, logits in P.propagate_in_video(st, reverse=True):
                sous[f] = (logits > 0).any(0)[0].numpy()
     for i in range(n):
         q0 = min(i//PAS, len(sous)-1); q1 = min(q0+1, len(sous)-1); t = (i - q0*PAS)/PAS if q1 > q0 else 0
         m = sous[q0].astype(np.float32)*(1-t) + sous[q1].astype(np.float32)*t
         masks[i] = m >= 0.5
     shutil.rmtree(js)
    np.savez_compressed(d + '.masks.npz', m=np.packbits(np.stack(masks), axis=-1))
    ref_i = p.get('ref', n//2); ref = lire(ref_i)
    H, W = ref.shape[:2]
    zone = np.zeros((H, W), np.uint8)
    for poly in p['zones']:
        cv2.fillPoly(zone, [np.int32(poly)], 1)
    # la plaque : on efface la zone ET la personne qui la touche, pour que LaMa ne recopie pas la personne
    pm = cv2.dilate(masks[ref_i].astype(np.uint8), np.ones((2*p.get('dil',9)+1,)*2,np.uint8))
    rgb = cv2.cvtColor(ref, cv2.COLOR_BGR2RGB); trou = ((zone | pm) > 0) if p.get('trou','tout') == 'tout' else zone > 0
    k = p.get('reduit', 1)
    # "copie" : vrais pixels pris juste à côté (bande [de, a] répétée en aller-retour le long de l'axe x ou y),
    # là où LaMa redessinerait le sapin. Fait AVANT LaMa, qui voit alors un fond propre.
    for cp in p.get('copie', []):
        cm = np.zeros((H, W), np.uint8); cv2.fillPoly(cm, [np.int32(cp['poly'])], 1)
        de, a = cp['de'], cp['a']; L = a - de; yy, xx = np.nonzero(cm)
        if cp.get('image'):   # vrai morceau pris sur une autre image (ex. le ciel d'un autre plan de la même vidéo)
            rx0, ry0, rx1, ry1 = cp['rect']; x0, x1, y0, y1 = xx.min(), xx.max()+1, yy.min(), yy.max()+1
            bande = cv2.imread(cp['image'])[ry0:ry1, rx0:rx1]
            grand = cv2.resize(bande, (int(x1-x0), int(y1-y0)), interpolation=cv2.INTER_CUBIC).astype(np.float32)
            if cp.get('ton'):   # même teinte que ce qu'il y a juste au-dessus
                grand += ref[max(y0-25, 0):y0, x0:x1].reshape(-1, 3).mean(0) - grand[:25].reshape(-1, 3).mean(0)
            src = np.clip(grand, 0, 255).astype(np.uint8)[yy-y0, xx-x0]
        elif cp.get('etire'):   # la bande est étirée sur toute la forme : pas de motif répété
            x0, x1, y0, y1 = xx.min(), xx.max()+1, yy.min(), yy.max()+1
            bande = ref[y0:y1, de:a] if cp['axe'] == 'x' else ref[de:a, x0:x1]
            src = cv2.resize(bande, (int(x1-x0), int(y1-y0)), interpolation=cv2.INTER_CUBIC)[yy-y0, xx-x0]
        else:
            t = ((xx if cp['axe'] == 'x' else yy) - de) % (2*L); t = de + np.where(t < L, t, 2*L-1-t)
            src = ref[yy, t] if cp['axe'] == 'x' else ref[t, xx]
        plein = rgb.copy(); plein[yy, xx] = cv2.cvtColor(src[None], cv2.COLOR_BGR2RGB)[0]
        al = cv2.GaussianBlur(cm.astype(np.float32), (cp.get('flou',7),)*2, 0)[..., None]
        rgb = (plein*al + rgb*(1-al)).astype(np.uint8); trou = trou & (cm == 0); zone = zone | cm
    # "ombre" : derrière les barreaux d'un banc, tout ce qui n'est pas du bois (feuillage, lumières) passe en ombre
    for om in p.get('ombre', []):
        om_m = np.zeros((H, W), np.uint8); cv2.fillPoly(om_m, [np.int32(om['poly'])], 1)
        r, g = rgb[..., 0].astype(int), rgb[..., 1].astype(int)
        hors = (om_m > 0) & ~((r - g > om.get('bois', 28)) & (r < 190))
        hors = cv2.dilate(hors.astype(np.uint8), np.ones((5,5), np.uint8)) & om_m
        al = cv2.GaussianBlur(hors.astype(np.float32), (5,5), 0)[..., None]
        fond = np.float32(om['couleur']) + np.random.default_rng(1).normal(0, 2.5, (H, W, 1))
        rgb = np.clip(fond*al + rgb*(1-al), 0, 255).astype(np.uint8); trou = trou & (om_m == 0); zone = zone | om_m
    if 'miroir' in p:   # prolonge vers le bas les vrais pixels situés au-dessus de la ligne y0
        y0 = p['miroir']; yy = np.arange(H); yy = np.where(yy >= y0, np.clip(2*y0 - yy, 0, H-1), yy); plaque = rgb[yy]
    elif k > 1:   # plus petit = LaMa garde mieux les grandes lignes (mur, fenêtre)
        sm = cv2.resize(rgb, (W//k, H//k), interpolation=cv2.INTER_AREA); tm = cv2.resize(trou.astype(np.uint8), (W//k, H//k)) > 0
        plaque = cv2.resize(lama(sm, tm, ctx=200), (W, H), interpolation=cv2.INTER_CUBIC)
        plaque = np.where(trou[..., None], plaque, rgb)   # hors du trou : pixels d'origine, nets
    else:
        plaque = lama(rgb, trou, ctx=p.get('ctx', 400))
    plaque = cv2.cvtColor(plaque, cv2.COLOR_RGB2BGR)
    cv2.imwrite(d+'/plaque.jpg', plaque)
    # la plaque suit la caméra (déplacement, zoom, rotation) : points du fond suivis de l'image de référence à chaque image
    K = np.ones((31,31), np.uint8)
    libre = ((cv2.dilate(masks[ref_i].astype(np.uint8), K) == 0) & (cv2.dilate(zone, K) == 0)).astype(np.uint8)*255
    gref = cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY)
    # d'abord des points proches de la zone (bien plus précis là où on recolle), sinon n'importe où
    pres = cv2.dilate(zone, np.ones((p.get('pres',241),)*2, np.uint8))*255
    pts = cv2.goodFeaturesToTrack(gref, 600, 0.005, 6, mask=cv2.bitwise_and(libre, pres))
    if pts is None or len(pts) < 25: pts = cv2.goodFeaturesToTrack(gref, 600, 0.005, 8, mask=libre)
    for i in range(n):
        img = lire(i)
        M = np.float32([[1,0,0],[0,1,0]])
        if pts is not None and len(pts) >= 8 and p.get('suivre', True):
            g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            lk = dict(winSize=(31,31), maxLevel=4)
            q, st, _ = cv2.calcOpticalFlowPyrLK(gref, g, pts, None, **lk)
            r, st2, _ = cv2.calcOpticalFlowPyrLK(g, gref, q, None, **lk)
            ok = (st[:,0] == 1) & (st2[:,0] == 1) & (np.linalg.norm((r - pts)[:,0], axis=1) < 1.0)
            if ok.sum() >= 8:
                A, _ = cv2.estimateAffinePartial2D(pts[ok], q[ok], ransacReprojThreshold=1.5)
                if A is not None and 0.75 < np.hypot(A[0,0], A[1,0]) < 1.33: M = np.float32(A)
        pl = cv2.warpAffine(plaque, M, (W,H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        z = cv2.warpAffine(zone, M, (W,H), flags=cv2.INTER_NEAREST)
        pers = masks[i].astype(np.uint8)
        if p.get('rogne',1): pers = cv2.erode(pers, np.ones((3,3),np.uint8))
        al = cv2.GaussianBlur(z.astype(np.float32), (9,9), 0) * (1 - cv2.GaussianBlur(pers.astype(np.float32), (3,3), 0))
        al = al[..., None]
        res = (pl*al + img*(1-al)).astype(np.uint8)
        cv2.imwrite(f'{d}/{i:05d}.png', res)
        if i == p.get('ap', n//2):
            ov = img.copy(); ov[masks[i]] = (ov[masks[i]]*0.5 + np.array([0,255,0])*0.5).astype(np.uint8)
            cv2.polylines(ov, [np.int32(q) for q in p['zones']], True, (0,0,255), 3)
            cv2.imwrite(d+'/apercu.jpg', np.hstack([ov, img, res]))
    shutil.rmtree(j)
    print(nom, n, 'images OK', flush=True)
