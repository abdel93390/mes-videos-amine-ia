"""Variante de decor.py (vidéos 04-06) : occ (objets qui passent, par différence), homo (caméra mobile,
plaque suivie par homographie), garde (polygones à ne pas toucher), gris (tissu écossais désaturé), uni (vêtement rendu uni).
Retirer une décoration derrière une personne (caméra fixe) : SAM2 détoure la personne,
LaMa refait une fois le décor de la zone, recollé partout où la personne n'est pas.
python decor_sapins.py base.mp4 sortie_dir plans.json [--plan nom]  -> sortie_dir/nom/%05d.png (images du plan)"""
import sys, json, os, subprocess, shutil, numpy as np, cv2, torch
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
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
    elif not p['personnes']:
     masks = [np.zeros(lire(0).shape[:2], bool)]*n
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
    if p.get('lisse'):   # bords du détourage lissés, petits trous bouchés
        def lisser(m):
            m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11)))
            nc, lab, st_, _ = cv2.connectedComponentsWithStats(1-m, connectivity=4)
            m[np.isin(lab, [c for c in range(1,nc) if st_[c,4] < 2500])] = 1
            return cv2.GaussianBlur(m.astype(np.float32),(7,7),0) > 0.5
        masks = [lisser(m) for m in masks]
    ref_i = p.get('ref', n//2); ref = lire(ref_i)
    H, W = ref.shape[:2]
    if 'homo' in p:
        orb = cv2.ORB_create(5000)
        hors = np.full((H,W),255,np.uint8)
        for poly in p['zones']: cv2.fillPoly(hors,[np.int32(poly)],0)
        def pts(img, m): return orb.detectAndCompute(cv2.cvtColor(img,cv2.COLOR_BGR2GRAY), m)
        kr, dr = pts(ref, cv2.bitwise_and(hors, ((~masks[ref_i])*255).astype(np.uint8)) & 255)
        HS = [None]*n
        def estimer(i):
            ki, di = pts(lire(i), ((~masks[i])*255).astype(np.uint8))
            if di is None: return None
            mm = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(dr, di)
            # fond seulement : on garde les points du haut de l'image (le décor)
            mm = [q for q in mm if kr[q.queryIdx].pt[1] < p.get('ymax', H)]
            if len(mm) < 12: return None
            A = np.float32([kr[q.queryIdx].pt for q in mm]); B = np.float32([ki[q.trainIdx].pt for q in mm])
            M, inl = cv2.estimateAffinePartial2D(A, B, ransacReprojThreshold=3)
            if M is None or inl.sum() < 10: return None
            return M
        HS = [estimer(i) for i in range(n)]
        ok = [i for i in range(n) if HS[i] is not None]
        print(nom, 'suivi trouvé sur', len(ok), '/', n, 'manquantes', [i for i in range(n) if HS[i] is None][:40])
        arr = np.array([HS[i] for i in ok])
        HS = [np.float32([[np.interp(i, ok, arr[:,r,c]) for c in range(3)] for r in range(2)]) for i in range(n)]
    zone = np.zeros((H, W), np.uint8)
    for poly in p['zones']:
        cv2.fillPoly(zone, [np.int32(poly)], 1)
    # la plaque : on efface la zone ET la personne qui la touche, pour que LaMa ne recopie pas la personne
    pm = cv2.dilate(masks[ref_i].astype(np.uint8), np.ones((2*p.get('dil',9)+1,)*2,np.uint8))
    rgb = cv2.cvtColor(ref, cv2.COLOR_BGR2RGB); trou = ((zone | pm) > 0) if p.get('trou','tout') == 'tout' else zone > 0
    k = p.get('reduit', 1)
    if 'passes' in p:   # la plaque en plusieurs passes ; 'coul' : n'effacer que ce qui n'est pas ciel/cadre
        hsv = cv2.cvtColor(ref, cv2.COLOR_BGR2HSV).astype(int); h_,s_,v_ = hsv[...,0],hsv[...,1],hsv[...,2]
        bleu = (h_>=90)&(h_<=128)&(s_>70)&(v_>120); creme = (h_>=8)&(h_<=38)&(s_<130)&(v_>135)
        plaque = rgb
        for num, q in enumerate(p['passes']):
            t_ = np.zeros((H,W),np.uint8); cv2.fillPoly(t_,[np.int32(q['poly'])],1)
            if 'copie' in q:
                sh = np.roll(plaque, q['copie'], axis=1); plaque = np.where(t_[...,None]>0, sh, plaque); continue
            if 'etire' in q:
                yy = q['etire']; plaque = np.where(t_[...,None]>0, plaque[yy][None], plaque); continue
            if 'coul' in q:
                t_ = (t_ & (~(bleu | (creme if q['coul']=='porte' else False))).astype(np.uint8))
                t_ = cv2.morphologyEx(t_, cv2.MORPH_OPEN, np.ones((3,3),np.uint8))
                t_ = cv2.dilate(t_, np.ones((11,11),np.uint8))
            if num == 0: t_ = t_ | pm
            plaque = lama(plaque, t_ > 0, ctx=q.get('ctx',250))
    elif 'miroir' in p:   # prolonge vers le bas les vrais pixels situés au-dessus de la ligne y0
        y0 = p['miroir']; yy = np.arange(H); yy = np.where(yy >= y0, np.clip(2*y0 - yy, 0, H-1), yy); plaque = rgb[yy]
    elif k > 1:   # plus petit = LaMa garde mieux les grandes lignes (mur, fenêtre)
        sm = cv2.resize(rgb, (W//k, H//k), interpolation=cv2.INTER_AREA); tm = cv2.resize(trou.astype(np.uint8), (W//k, H//k)) > 0
        plaque = cv2.resize(lama(sm, tm, ctx=200), (W, H), interpolation=cv2.INTER_CUBIC)
    else:
        plaque = lama(rgb, trou, ctx=p.get('ctx', 400))
    plaque = cv2.cvtColor(plaque, cv2.COLOR_RGB2BGR)
    if 'quad' in p:   # vitre refaite en miroir de la vitre voisine (vrais pixels)
        dq, sq = np.float32(p['quad'][0]), np.float32(p['quad'][1])
        T = cv2.getPerspectiveTransform(sq, dq); w_ = cv2.warpPerspective(ref, T, (W,H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        m_ = np.zeros((H,W),np.float32); cv2.fillPoly(m_,[np.int32(dq)],1.0); m_ = cv2.GaussianBlur(m_,(3,3),0)[...,None]
        plaque = (w_*m_ + plaque*(1-m_)).astype(np.uint8)
    if 'bord' in p:
        bx, by = p['bord']; plaque[:by, :bx] = plaque[:by, bx:bx+1]
    cv2.imwrite(d+'/plaque.jpg', plaque)
    if 'gris' in p:   # le banc sans personne devant : médiane des images du plan
        med = np.median(np.stack([lire(i) for i in range(0, n, 4)]), axis=0).astype(np.uint8)
    if 'fond' in p:   # le décor sans personne : médiane des pixels jamais couverts
        pile = np.ma.stack([np.ma.array(lire(i), mask=np.repeat(cv2.dilate(masks[i].astype(np.uint8),np.ones((15,15),np.uint8))[...,None]>0,3,axis=2)) for i in range(0,n,4)])
        med_ = np.ma.median(pile, axis=0); vu = ~np.ma.getmaskarray(med_)[...,0]; bg = med_.filled(0).astype(np.uint8)
        del pile
    for i in range(n):
        img = lire(i)
        if 'homo' in p: M = HS[i]
        else:
            dx, dy, _ = decalage(ref, img, zone > 0)
            if abs(dx) > 25 or abs(dy) > 25 or not p.get('suivre', True): dx = dy = 0
            M = np.float32([[1,0,dx],[0,1,dy]])
        pl = cv2.warpAffine(plaque, M, (W,H), borderMode=cv2.BORDER_REPLICATE)
        if 'homo' in p:
            z = np.zeros((H,W),np.uint8)
            for poly in p['zones']: cv2.fillPoly(z, [np.int32(cv2.transform(np.float32([poly]), M)[0])], 1)
        else: z = cv2.warpAffine(zone, M, (W,H), flags=cv2.INTER_NEAREST)
        pers = masks[i].astype(np.uint8)
        if 'net' in p:   # couronne ramassée par le détourage autour de la tête : retirée (vert, ruban rouge)
            hv = cv2.cvtColor(img,cv2.COLOR_BGR2HSV).astype(int)
            mauvais = (((hv[...,0]>=34)&(hv[...,0]<=100)&(hv[...,1]>40))).astype(np.uint8)
            ruban = (((hv[...,0]<=6)|(hv[...,0]>=172))&(hv[...,1]>175)&(hv[...,2]>75)); ruban[300:] = False
            mauvais |= ruban.astype(np.uint8)
            mauvais = cv2.dilate(mauvais, np.ones((5,5),np.uint8)); mauvais[p['net']:] = 0
            pers = pers & (1-mauvais)
        if 'fond' in p:   # soustraction du décor : est devant tout ce qui diffère nettement du décor d'origine
            hv = cv2.cvtColor(img,cv2.COLOR_BGR2HSV).astype(int); h_,s_,v_ = hv[...,0],hv[...,1],hv[...,2]
            df = cv2.absdiff(cv2.GaussianBlur(img,(7,7),0), cv2.GaussianBlur(bg,(7,7),0)).max(2)
            vert = ((h_>=22)&(h_<=100)&(s_>60)&(v_<200)).astype(np.uint8)   # aiguilles du sapin
            vert = cv2.dilate(cv2.morphologyEx(vert, cv2.MORPH_OPEN, np.ones((3,3),np.uint8)), np.ones((5,5),np.uint8))
            fg = ((df>p['fond']) & (vert==0)).astype(np.uint8)
            fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((7,7),np.uint8))
            fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((15,15),np.uint8))
            nc, lab, st_, _ = cv2.connectedComponentsWithStats(fg)
            fg = np.isin(lab, [c for c in range(1,nc) if st_[c,4] > 2500]).astype(np.uint8)
            nc, lab, st_, _ = cv2.connectedComponentsWithStats(1-fg, connectivity=4)
            fg[np.isin(lab, [c for c in range(1,nc) if st_[c,4] < 4000]) & (vert==0) & (df>12)] = 1
            sam = pers.copy()
            pers = np.where(vu, fg, pers).astype(np.uint8)
            if 'bras' in p and p['bras'][0] <= i <= p['bras'][1]:   # autour du bras : devant ET détouré
                r_ = np.zeros((H,W),np.uint8); cv2.fillPoly(r_,[np.int32(p['bras'][2])],1)
                cg = cv2.morphologyEx(((s_<75)&(v_>35)&(v_<215)&(df>24)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((13,13),np.uint8))
                nc, lab, st_, _ = cv2.connectedComponentsWithStats(cg)
                cg = cv2.dilate(np.isin(lab, [c for c in range(1,nc) if st_[c,4] > 2500]).astype(np.uint8), np.ones((9,9),np.uint8))
                pers[r_>0] = (fg & (sam | cg))[r_>0]
        if 'vert' in p:   # aiguilles et guirlandes prises dans le détourage : retirées
            hv = cv2.cvtColor(img,cv2.COLOR_BGR2HSV).astype(int)
            sv = ((hv[...,0]>=18)&(hv[...,0]<=100)&(hv[...,1]>55)&(hv[...,2]<215)).astype(np.uint8)
            sv = cv2.dilate(cv2.morphologyEx(sv, cv2.MORPH_OPEN, np.ones((3,3),np.uint8)), np.ones((9,9),np.uint8))
            gz = np.zeros((H,W),np.uint8); cv2.fillPoly(gz,[np.int32(p['vert'])],1)
            pers = pers & (1-(sv & gz))
        if p.get('rogne',1): pers = cv2.erode(pers, np.ones((3,3),np.uint8))
        if 'cles' in p:   # caméra qui marche : zone donnée à quelques images, décor refait image par image
            ks = sorted(int(k) for k in p['cles']); arr = np.float32([p['cles'][str(k)] for k in ks])
            poly = np.float32([[np.interp(i, ks, arr[:,a_,b_]) for b_ in range(2)] for a_ in range(arr.shape[1])])
            z = np.zeros((H,W),np.uint8); cv2.fillPoly(z, [np.int32(poly)], 1)
            pmi = cv2.dilate(masks[i].astype(np.uint8), np.ones((7,7),np.uint8))
            pl = cv2.cvtColor(lama(cv2.cvtColor(img,cv2.COLOR_BGR2RGB), (z|pmi)>0, ctx=200), cv2.COLOR_RGB2BGR)
        al = cv2.GaussianBlur(z.astype(np.float32), (9,9), 0) * (1 - cv2.GaussianBlur(pers.astype(np.float32), (3,3), 0))
        if 'occ' in p and p['occ'][0] <= i <= p['occ'][1]:   # ce qui passe devant le décor reste
            rf = cv2.warpAffine(ref, M, (W,H), borderMode=cv2.BORDER_REPLICATE)
            df = cv2.absdiff(cv2.GaussianBlur(img,(7,7),0), cv2.GaussianBlur(rf,(7,7),0)).max(2)
            oc = cv2.morphologyEx((df > 40).astype(np.uint8), cv2.MORPH_OPEN, np.ones((11,11),np.uint8))
            oc = cv2.morphologyEx(oc, cv2.MORPH_CLOSE, np.ones((25,25),np.uint8))
            nc, lab, st_, _ = cv2.connectedComponentsWithStats(oc)
            oc = np.isin(lab, [c for c in range(1,nc) if st_[c,4] > 4000]).astype(np.uint8)
            if oc.any():   # grand objet devant : tout ce qu'il enferme est à lui
                oc = cv2.morphologyEx(cv2.copyMakeBorder(oc,0,0,0,60,cv2.BORDER_REPLICATE), cv2.MORPH_CLOSE, np.ones((81,81),np.uint8))[:, :W]
                cs, _ = cv2.findContours(oc, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); cv2.drawContours(oc, cs, -1, 1, -1)
            al *= 1 - cv2.GaussianBlur(cv2.dilate(oc, np.ones((5,5),np.uint8)).astype(np.float32),(5,5),0)
        for poly in p.get('garde', []):
            g_ = np.zeros((H,W),np.float32); cv2.fillPoly(g_, [np.int32(cv2.transform(np.float32([poly]), M)[0])], 1.0)
            al *= 1 - cv2.GaussianBlur(g_,(3,3),0)
        if p.get('sac'):   # sac bordeaux tenu devant le décor : gardé en entier
            hv = cv2.cvtColor(img,cv2.COLOR_BGR2HSV)
            sc = (((hv[...,0]<=12)|(hv[...,0]>=160))&(hv[...,1]>110)&(hv[...,2]>25)&(hv[...,2]<150)).astype(np.uint8)
            sc = cv2.morphologyEx(sc, cv2.MORPH_OPEN, np.ones((5,5),np.uint8))
            nc, lab, st_, _ = cv2.connectedComponentsWithStats(sc)
            sc = np.isin(lab, [c for c in range(1,nc) if st_[c,4] > 6000]).astype(np.uint8)
            sc[:p['sac'][1]] = 0; sc[:, :p['sac'][0]] = 0
            if sc.any():
                sc = cv2.morphologyEx(sc, cv2.MORPH_CLOSE, np.ones((25,25),np.uint8))
                cs, _ = cv2.findContours(sc, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); cv2.drawContours(sc, cs, -1, 1, -1)
            al *= 1 - cv2.GaussianBlur(sc.astype(np.float32),(3,3),0)
        if 'rouge' in p:   # tissu bordeaux devant le décor
            hv = cv2.cvtColor(img,cv2.COLOR_BGR2HSV)
            pr = (((hv[...,0]<=9)|(hv[...,0]>=168))&(hv[...,1]>110)&(hv[...,2]>35)).astype(np.uint8)
            pr = cv2.morphologyEx(pr, cv2.MORPH_OPEN, np.ones((25,25),np.uint8))
            nc, lab, st_, _ = cv2.connectedComponentsWithStats(pr)
            pr = np.isin(lab, [c for c in range(1,nc) if st_[c,4] > p['rouge']]).astype(np.uint8)
            al *= 1 - cv2.GaussianBlur(pr.astype(np.float32),(3,3),0)
        if 'prot' in p:   # tissu clair / peau devant le décor : grandes surfaces gardées
            hv = cv2.cvtColor(img,cv2.COLOR_BGR2HSV)
            vmin, smax, ouv = (25, 120, 29) if p.get('sombre') and p['sombre'][0] <= i <= p['sombre'][1] else (55, p.get('gs',70), 17)
            camel = (hv[...,0]>=6)&(hv[...,0]<=28)&(hv[...,1]>55)&(hv[...,2]>(70 if vmin<55 else 95))
            gris_ = (hv[...,1]<smax)&(hv[...,2]>vmin)&(hv[...,2]<215)
            pr = cv2.morphologyEx((camel|gris_).astype(np.uint8), cv2.MORPH_OPEN, np.ones((ouv,ouv),np.uint8))
            nc, lab, st_, _ = cv2.connectedComponentsWithStats(pr)
            pr = np.isin(lab, [c for c in range(1,nc) if st_[c,4] > p['prot'] and (st_[c,1]+st_[c,3] > 430 or (p.get('sombre') and p['sombre'][0] <= i <= p['sombre'][1] and st_[c,2] > 300))]).astype(np.uint8)
            if p.get('sombre') and p['sombre'][0] <= i <= p['sombre'][1]: pr = np.maximum.accumulate(pr, axis=0)
            if pr.any(): pr = cv2.morphologyEx(pr, cv2.MORPH_CLOSE, np.ones((9,9),np.uint8))
            al *= 1 - cv2.GaussianBlur(pr.astype(np.float32),(3,3),0)
        al = al[..., None]
        res = (pl*al + img*(1-al)).astype(np.uint8)
        for poly in p.get('gris', []):   # tissu écossais -> gris neutre
            g_ = np.zeros((H,W),np.float32); cv2.fillPoly(g_, [np.int32(cv2.transform(np.float32([poly]), M)[0])], 1.0)
            g_ = cv2.GaussianBlur(g_,(9,9),0) * (1-cv2.GaussianBlur(masks[i].astype(np.float32),(3,3),0))
            libre = (cv2.absdiff(cv2.GaussianBlur(img,(5,5),0), cv2.GaussianBlur(med,(5,5),0)).max(2) < 28).astype(np.uint8)
            libre = cv2.morphologyEx(libre, cv2.MORPH_OPEN, np.ones((5,5),np.uint8))
            g_ *= cv2.GaussianBlur(libre.astype(np.float32),(5,5),0)
            gv = cv2.cvtColor(res,cv2.COLOR_BGR2GRAY).astype(np.float32)
            doux = cv2.GaussianBlur(gv,(0,0),4); gv = doux + (gv-doux)*0.35
            res = (res*(1-g_[...,None]) + np.dstack([gv*0.95]*3)*g_[...,None]).clip(0,255).astype(np.uint8)
        if 'points' in p:   # petites lumières colorées restantes (guirlandes) : bouchées image par image
            hv = cv2.cvtColor(res,cv2.COLOR_BGR2HSV)
            g_ = np.zeros((H,W),np.uint8)
            for poly in p['points']['zones']: cv2.fillPoly(g_, [np.int32(cv2.transform(np.float32([poly]), M)[0])], 1)
            v8 = hv[...,2]
            th = cv2.morphologyEx(res.max(2), cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(17,17)))
            dots = ((th > p['points'].get('seuil',35)) & (hv[...,1] > p['points'].get('sat',60)) & (v8 > 110) & (g_>0)).astype(np.uint8)
            nc, lab, st_, _ = cv2.connectedComponentsWithStats(dots)
            dots = np.isin(lab, [c for c in range(1,nc) if st_[c,4] < p['points'].get('aire',260)]).astype(np.uint8)
            dots = cv2.dilate(dots, np.ones((p['points'].get('dil',7),)*2,np.uint8)) & (1-masks[i].astype(np.uint8))
            if dots.any(): res = cv2.inpaint(res, dots, 4, cv2.INPAINT_TELEA)
        if 'crop' in p:   # recadrage qui sort le décor de l'image (vrais pixels)
            x0, y0, lw = p['crop']; lh = int(round(lw*H/W))
            res = cv2.resize(res[y0:y0+lh, x0:x0+lw], (W,H), interpolation=cv2.INTER_LANCZOS4)
        cv2.imwrite(f'{d}/{i:05d}.png', res)
        if i == p.get('ap', n//2):
            ov = img.copy(); ov[masks[i]] = (ov[masks[i]]*0.5 + np.array([0,255,0])*0.5).astype(np.uint8)
            cv2.polylines(ov, [np.int32(q) for q in p['zones']], True, (0,0,255), 3)
            cv2.imwrite(d+'/apercu.jpg', np.hstack([ov, img, res]))
    shutil.rmtree(j)
    print(nom, n, 'images OK', flush=True)
