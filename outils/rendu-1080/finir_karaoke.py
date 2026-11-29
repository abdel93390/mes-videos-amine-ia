"""Dernière passe UNIQUE d'une vidéo dont la base est déjà finie (textes français posés, image nette par IA, 1080x1920) :
sous-titres karaoké À OMBRE (style de la fiche rendu.sous_titres : texte blanc à ombre, comme les sous-titres d'origine,
sans bandeau ; le mot en train d'être dit s'écrit dans la couleur --couleur), textes de la fiche (rendu.textes, ex. accroche),
coupe du début, son (mix.wav), et UNE seule compression (crf de la fiche, 20 conseillé). Remplace rendu.py + recoupe + recompression.
Les sous-titres sont exactement ceux de rendu.py (mêmes moments, mêmes coupures de ligne, même taille, même ombre).
Usage : python3 finir_karaoke.py <dossier> <base.mp4> <sortie.mp4> [--couleur 216,27,96] [--autre 255,214,0] [--debut 118] [--crf 20] [--fin N] [--preset slow]
  --autre : couleur du mot dit quand l'image derrière lui a déjà la couleur du karaoké (pull rouge, flacon rose) : choisie toute seule.
  <dossier> : fiche.json (rendu.sous_titres en mode "phrase", rendu.textes), analyse.json (fps, images, taille), tts/*.json, mix.wav.
  --debut N : les N premières images sont coupées (début statique), le son aussi. --fin N : s'arrêter à l'image N (essai court).
  --inserer extrait.mp4:liste.json[,extrait2.mp4:liste2.json] : images corrigées après coup (liste croissante de leurs numéros dans la base), prises à la place de la base.
  --couleurs leger|marque : couleurs plus vives (vibrance, contraste, un peu plus chaud), sauf sur les images --sans-couleurs a-b,c-d
  (plans photos du produit : ses couleurs restent exactes). Les textes et sous-titres ne sont pas touchés.
  "positions": [[image_début, image_fin, y], ...] dans rendu.sous_titres : sous-titres à une autre hauteur sur ces images (ex. sous le flacon).
  Sous-titres nets (demande de l'élève : « pas de flou ») : dans rendu.sous_titres, "contour": 4, "espace_mots": 6, "flou": 0, "decalage": [2, 3].
  Textes de la fiche : "fond" {couleur, marge_x, marge_y, rayon} = bulle derrière le texte ; "fondu" [entrée, sortie] en images.
  --essai A-B : essai sur un passage, <base.mp4> étant un extrait qui commence à l'image A (ex. agrandi vite avec ffmpeg).
Écrit aussi <dossier>/cues.json décalé de --debut (pour controle.py sur la vidéo coupée). Testé sur MYBEET (28/11/2026)."""
import argparse,json,os,re,subprocess,sys,time
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
sys.path.insert(0,'/home/user/amine-monteur-video-ia/amine/scripts')
import rendu   # méthode du formateur, lecture seule : on réutilise ses fonctions telles quelles
P=argparse.ArgumentParser();P.add_argument('dossier');P.add_argument('base');P.add_argument('sortie')
P.add_argument('--couleur',default='216,27,96');P.add_argument('--autre',default='255,214,0');P.add_argument('--debut',type=int,default=0);P.add_argument('--fin',type=int,default=0)
P.add_argument('--crf',type=int,default=0);P.add_argument('--essai',default='');P.add_argument('--inserer',default='');P.add_argument('--couleurs',default='');P.add_argument('--sans-couleurs',default='');P.add_argument('--preset',default='slow');A=P.parse_args();d=A.dossier
f=json.load(open(os.path.join(d,'fiche.json')));an=json.load(open(os.path.join(d,'analyse.json')));fps=an['fps'];N=an['images']
R=f['rendu'];st=R['sous_titres'];W,H=an['largeur'],an['hauteur'];KA=tuple(int(x) for x in A.couleur.split(','));KB=tuple(int(x) for x in A.autre.split(','))
assert st.get('mode','phrase')=='phrase',"mode phrase seulement"
crf=A.crf or R.get('crf',20);fin=min(A.fin or N,N)

# 1. sous-titres : ceux de rendu.py, plus le moment de chaque mot (alignement de la voix finale)
cues=rendu.fabrique_cues(d,f,st,fps,N);ex=set(st.get('ids_exclus',[]));mots={}
for l in f['lignes']:
    if l['id'] in ex:continue
    al=json.load(open(os.path.join(d,'tts',l['id']+'.json')));full=''.join(al['characters']);S=al['character_start_times_seconds']
    parts=st.get('scinder',{}).get(l['id']) or [full.strip()];pos=0
    for p in parts:
        j=full.index(p,pos);pos=j+len(p);q=j;ts=[]
        for w in p.split():q=full.index(w,q);ts.append(l['debut']+S[q]);q+=len(w)
        mots.setdefault((round((l['debut']+S[j])*fps),p),ts)
PONCT=re.compile(r"^[!?:;»«…%.,]+$")
def etat(k,o):
    """(lignes, mot actif (ligne, premier, dernier token) ou None) du sous-titre k à l'image o"""
    a,b,t=cues[k];lignes=rendu.coupe(t,st.get('max_car_ligne',30));ts=mots.get((a,t))
    if not ts:return tuple(lignes),None
    tok=[(li,wi) for li,ln in enumerate(lignes) for wi,_ in enumerate(ln.split())];words=[w for ln in lignes for w in ln.split()]
    if len(tok)!=len(ts):return tuple(lignes),None
    act=None
    for i,(w,t0) in enumerate(zip(words,ts)):
        if PONCT.match(w):continue
        if t0*fps<=o+0.5:act=i
    if act is None:return tuple(lignes),None
    e=act
    while e+1<len(words) and PONCT.match(words[e+1]) and tok[e+1][0]==tok[act][0]:e+=1   # « Papa ! » : le point reste avec son mot
    return tuple(lignes),(tok[act][0],tok[act][1],tok[e][1])
def calque(lignes,act,img):
    """style « net » si la fiche a "contour" (px) : contour noir franc + ombre décalée nette, mots dessinés un par un
    et écartés de "espace_mots" (px) pour que le contour ne les colle pas ; sinon ombre floue (ancien style de rendu.py)."""
    s=st;fnt,taille=rendu.ajuste(max(lignes,key=len),s.get('largeur',600),s.get('taille',36),s.get('graisse',700),nom=s.get('police'))
    blanc=tuple(s.get('couleur',[255,255,255]));ombre=tuple(s.get('couleur_ombre',[0,0,0]));dx,dy=s.get('decalage',[1,2]);trait=s.get('trait',3)
    net=s.get('contour') is not None;ct=s.get('contour',0);esp=s.get('espace_mots',0) if net else 0
    base=Image.new('RGBA',(W,H),(0,0,0,0));sh=Image.new('RGBA',(W,H),(0,0,0,0));dr=ImageDraw.Draw(base);ds=ImageDraw.Draw(sh)
    lh=int(taille*s.get('interligne',1.28));y=s.get('y',int(H*0.8))
    for pa,pb,py in s.get('positions',[]):   # autre hauteur sur certaines images (ex. sous le produit au plan de fin)
        if pa<=o_courant[0]<=pb:y=py
    y0=y-lh*(len(lignes)-1)/2;x=W/2;sp=fnt.getlength(' ')+esp
    for n,l in enumerate(lignes):
        yy=y0+n*lh;ws=l.split();larg=sum(fnt.getlength(w) for w in ws)+sp*(len(ws)-1);xs=[];xx=x-larg/2
        for w in ws:xs.append(xx);xx+=fnt.getlength(w)+sp
        col=[blanc]*len(ws)
        if act is not None and act[0]==n:
            xm=xs[act[1]];xe=xs[act[2]]+fnt.getlength(ws[act[2]])
            zone=img[max(0,int(yy-taille*0.55)):int(yy+taille*0.55),max(0,int(xm)):int(xe)]
            proche=float((np.linalg.norm(zone-np.array(KA,np.float32),axis=-1)<100).mean()) if zone.size else 0
            for j in range(act[1],act[2]+1):col[j]=KB if proche>0.2 else KA
        for w,xw,c in zip(ws,xs,col):
            if net:
                ds.text((xw+dx,yy+dy),w,font=fnt,fill=(*ombre,170),anchor='lm',stroke_width=ct,stroke_fill=(*ombre,170))   # ombre décalée
                dr.text((xw,yy),w,font=fnt,fill=(*c,255),anchor='lm',stroke_width=ct,stroke_fill=(*ombre,255))           # contour franc
            else:
                ds.text((xw+dx,yy+dy),w,font=fnt,fill=(*ombre,215),anchor='lm',stroke_width=trait,stroke_fill=(*ombre,215))
                dr.text((xw,yy),w,font=fnt,fill=(*c,255),anchor='lm')
    fl=s.get('flou',2.0)
    if fl>0:sh=sh.filter(ImageFilter.GaussianBlur(fl))
    return rendu.Calque(Image.alpha_composite(sh,base))
o_courant=[0]
qui=[None]*N   # sous-titre affiché à chaque image (le premier qui couvre l'image, comme rendu.py)
for k,(a,b,t) in enumerate(cues):
    for o in range(max(0,a),min(N,b)):
        if qui[o] is None:qui[o]=k
textes=[(t['images'][0],t['images'][1],t) for t in R.get('textes',[])]
def calque_texte(t):
    return rendu.texte_ombre(W,H,t['lignes'],t['y'],t.get('taille',46),t.get('graisse',700),tuple(t.get('couleur',[255,255,255])),tuple(t.get('couleur_ombre',[0,0,0])),
                             tuple(t.get('decalage',[1,2])),t.get('flou',2.0),t.get('trait',3),t.get('x'),t.get('interligne',1.08),t.get('largeur',590),t.get('police'),fond=t.get('fond'))
def pose(c,a,k=1.0):
    if k>=1:c.pose(a);return
    if c.arr is None:return
    al=c.arr[...,3:4]/255*k;reg=a[c.y0:c.y1,c.x0:c.x1];reg[:]=reg*(1-al)+c.arr[...,:3]*al
def niveau(t,o):
    a0,b0=t['images'];fi,fo=t.get('fondu',[0,0])
    return min(1.0,(o-a0+1)/fi if fi else 1.0,(b0-o+1)/fo if fo else 1.0)
GRADES={'leger':'vibrance=intensity=0.15,eq=contrast=1.05,colorbalance=rm=0.025:bm=-0.025',
        'marque':'vibrance=intensity=0.3,eq=contrast=1.09,colorbalance=rm=0.045:bm=-0.045'}
def grade(sans):
    if not A.couleurs:return ''
    ex='+'.join(f'between(n,{x.split("-")[0]},{x.split("-")[1]})' for x in sans.split(',') if x)
    en=f":enable='not({ex})'" if ex else ''
    return ','.join(f+en for f in GRADES[A.couleurs].split(','))+','

# 2. une seule passe : lecture de la base, textes + sous-titres, compression unique avec le son coupé pareil
D0,tdeb=A.debut,A.debut
if A.essai:D0,fin=map(int,A.essai.split('-'));tdeb=0
w0,h0=map(int,subprocess.run(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=width,height','-of','csv=p=0',A.base],capture_output=True,text=True).stdout.strip().split(','))
assert (w0,h0)==(W,H),f"base {w0}x{h0} au lieu de {W}x{H}"
rd=subprocess.Popen(['ffmpeg','-v','error','-i',A.base,'-vf',(grade(A.sans_couleurs) if not A.essai else grade(''))+f'trim=start_frame={tdeb}:end_frame={tdeb+fin-D0},setpts=PTS-STARTPTS','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
mix=os.path.join(d,'mix.wav');son=['-ss',f'{D0/fps:.6f}','-i',mix] if os.path.exists(mix) else []
wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),'-i','-']+son+['-map','0:v']+(['-map','1:a','-c:a','aac','-b:a','192k'] if son else [])+
                    ['-c:v','libx264','-crf',str(crf),'-preset',A.preset,'-profile:v','high','-pix_fmt','yuv420p','-movflags','+faststart','-shortest',A.sortie],stdin=subprocess.PIPE)
cache={};t0=time.time();fs=W*H*3;INSs={};lecteurs=[]
for paire in [x for x in A.inserer.split(',') if x]:   # plusieurs extraits possibles : a.mp4:a.json,b.mp4:b.json
    vi,li=paire.rsplit(':',1);INS=json.load(open(li));assert INS==sorted(INS)
    dans=[any(int(x.split('-')[0])<=k<=int(x.split('-')[1]) for x in A.sans_couleurs.split(',') if x) for k in INS]
    assert all(dans) or not any(dans),'extrait à cheval sur une zone sans couleurs : le couper en deux'
    ins=subprocess.Popen(['ffmpeg','-v','error','-i',vi]+(['-vf',grade('').rstrip(',')] if A.couleurs and not any(dans) else [])+['-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    while INS and INS[0]<D0:ins.stdout.read(fs);INS.pop(0)
    for k in INS:assert k not in INSs,f'image {k} dans deux extraits';INSs[k]=len(lecteurs)
    lecteurs.append(ins)
for o in range(D0,fin):
    raw=rd.stdout.read(fs)
    if len(raw)<fs:print('base trop courte à l\'image',o);break
    if o in INSs:raw=lecteurs[INSs[o]].stdout.read(fs);assert len(raw)==fs
    tt=[t for a0,b0,t in textes if a0<=o<=b0];k=qui[o]
    if not tt and k is None:wr.stdin.write(raw);continue
    a=np.frombuffer(raw,np.uint8).reshape(H,W,3).astype(np.float32)
    for t in tt:
        c=cache.get(('t',id(t)))
        if c is None:c=cache[('t',id(t))]=calque_texte(t)
        pose(c,a,niveau(t,o))
    if k is not None:
        o_courant[0]=o;yp=next((py for pa,pb,py in st.get('positions',[]) if pa<=o<=pb),None);e=(k,yp)+etat(k,o);c=cache.get(e)
        if c is None:
            if len(cache)>40:cache={x:v for x,v in cache.items() if x[0]=='t'}
            c=cache[e]=calque(e[2],e[3],a)
        c.pose(a)
    wr.stdin.write(np.clip(a,0,255).astype(np.uint8).tobytes())
    if (o-D0)%1000==999:print(f'{o+1-D0} / {fin-D0} images, {time.time()-t0:.0f} s',flush=True)
wr.stdin.close();wr.wait();rd.wait()
if not A.essai:json.dump([[a-D0,b-D0,t] for a,b,t in cues if b>D0],open(os.path.join(d,'cues.json'),'w'),ensure_ascii=False)
print('fini ->',A.sortie,f'{time.time()-t0:.0f} s ;',len(cues),'sous-titres karaoké')
