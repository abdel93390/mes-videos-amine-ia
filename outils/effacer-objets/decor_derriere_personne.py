"""Retirer une décoration derrière une personne (caméra fixe) : SAM2 détoure la personne,
LaMa refait une fois le décor de la zone, recollé partout où la personne n'est pas.
python decor.py base.mp4 sortie_dir plans.json [--plan nom]  -> sortie_dir/nom/%05d.png (images du plan)"""
import sys, json, os, subprocess, shutil, numpy as np, cv2, torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from effacer_objets import Lama, decalage
from sam2.build_sam import build_sam2_video_predictor
torch.set_num_threads(4)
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
     with torch.inference_mode():
        st = P.init_state(video_path=j, offload_video_to_cpu=True)
        for o, obj in enumerate(p['personnes']):
            for k, q in obj.items():
                pts = q.get('pos', []) + q.get('neg', [])
                P.add_new_points_or_box(st, frame_idx=int(k), obj_id=o+1,
                    points=np.float32(pts) if pts else None,
                    labels=np.int32([1]*len(q.get('pos', []))+[0]*len(q.get('neg', []))) if pts else None,
                    box=np.float32(q['box']) if 'box' in q else None)
        prem = min(int(k) for o in p['personnes'] for k in o)
        for f, ids, logits in P.propagate_in_video(st):
            masks[f] = (logits > 0).any(0)[0].numpy()
        if prem > 0:
            for f, ids, logits in P.propagate_in_video(st, reverse=True):
                masks[f] = (logits > 0).any(0)[0].numpy()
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
    if 'miroir' in p:   # prolonge vers le bas les vrais pixels situés au-dessus de la ligne y0
        y0 = p['miroir']; yy = np.arange(H); yy = np.where(yy >= y0, np.clip(2*y0 - yy, 0, H-1), yy); plaque = rgb[yy]
    elif k > 1:   # plus petit = LaMa garde mieux les grandes lignes (mur, fenêtre)
        sm = cv2.resize(rgb, (W//k, H//k), interpolation=cv2.INTER_AREA); tm = cv2.resize(trou.astype(np.uint8), (W//k, H//k)) > 0
        plaque = cv2.resize(lama(sm, tm, ctx=200), (W, H), interpolation=cv2.INTER_CUBIC)
    else:
        plaque = lama(rgb, trou, ctx=p.get('ctx', 400))
    plaque = cv2.cvtColor(plaque, cv2.COLOR_RGB2BGR)
    cv2.imwrite(d+'/plaque.jpg', plaque)
    for i in range(n):
        img = lire(i)
        dx, dy, _ = decalage(ref, img, zone > 0)
        if abs(dx) > 25 or abs(dy) > 25 or not p.get('suivre', True): dx = dy = 0
        M = np.float32([[1,0,dx],[0,1,dy]])
        pl = cv2.warpAffine(plaque, M, (W,H), borderMode=cv2.BORDER_REPLICATE)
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
