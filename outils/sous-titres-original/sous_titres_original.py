"""Sous-titres au STYLE DE LA PUB D'ORIGINE (texte blanc, ombre noire décalée, sans fond ni couleurs) sur une base 1080 propre
(sous-titres d'origine effacés, lèvres, IA de netteté), avec les textes d'une fiche existante (rendu.textes karaoké, accroche, patchs).
Usage : python3 sous_titres_original.py <base_1080.mp4> <fiche.json> <sortie.mp4> --debut K0 [--fin K1] [--test 130,300] [--crf 20 | --sans-perte]
  La base commence à l'image K0 de la vidéo d'origine. --test : seulement ces images, en PNG (<sortie>_<n>.png).
  Cartes : les mots karaoké d'une même fenêtre sont réunis par ligne (même y), les fenêtres consécutives au même texte fusionnées,
  trous de 4 images ou moins comblés (pas de clignotement) ; liste écrite dans <sortie>_cartes.json.
  Style mesuré sur MB1470 (pub MyBeet, 720x1280) : Montserrat SemiBold 60 px en 1080, 69 px entre lignes, centre du bloc y 1364,
  ombre décalée 3,4 px, flou 1,4, opacité 0,9 (réglables : --taille --pas --y --ombre --flou --opacite --police).
Karaoké par défaut (demande de l'élève, 02/12/2026) : le mot dit prend sa couleur de la fiche (rose, jaune), le reste en blanc,
  même ombre ; --sans-karaoke : tout en blanc.
Pourquoi : l'élève a refusé le fond sombre derrière les sous-titres (MB1470 v11, 02/12/2026) et voulait le style de l'original.
Options ajoutées le 03/12/2026 (MB1470 v14, demande de l'élève : « refaire les sous-titres avec la barre ») :
  --remplacer seg.mp4:K (répétable) : les images de seg.mp4 remplacent celles de la base à partir de l'image K (plans refaits, ex. pot du produit).
  --fond-sombre sub_boxes.json : fond noir arrondi (opacité --fond-opacite 0.8, --marge 26,16, --rayon 22) derrière chaque sous-titre,
    élargi à la zone des anciens sous-titres effacés (sub_boxes.json : image -> x0,y0,x1,y1 en repère 360x640, multiplié par 3) :
    zéro flou visible là où l'ancien texte a été effacé. Anciens sous-titres sans sous-titre français : fond de la carte voisine (20 images
    au plus), sinon fond seul sur l'ancienne zone.
  --produit a-b,c-d : plages où le produit est à l'image : fond serré autour des mots seulement (ne cache pas le produit). Pareil pour
    les cartes en jaune (bandeaux d'offre).
  --depuis K : n'écrire que les images à partir de K (essai de 30 s sans tout rendre).
  Pourquoi pas fond_sombre_fini.py sur une vidéo finie : son ombre décalée y est prise pour du flou, des lettres sortaient grises ou
  coupées (« la troisième », « Prenez soin »). Rendu natif ici : lettres nettes."""
import sys,os,json,argparse,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
sys.path.insert(0,'/home/user/amine-monteur-video-ia/amine/scripts')
from rendu import texte_ombre,patch_calque,Calque
A=argparse.ArgumentParser();A.add_argument('base');A.add_argument('fiche');A.add_argument('sortie')
A.add_argument('--debut',type=int,default=0);A.add_argument('--fin',type=int,default=10**9);A.add_argument('--test')
A.add_argument('--crf',type=int,default=20);A.add_argument('--sans-perte',action='store_true')
A.add_argument('--police',default='/home/user/mes-videos-amine-ia/outils/polices/Montserrat-SemiBold.ttf')
A.add_argument('--taille',type=int,default=60);A.add_argument('--pas',type=int,default=69);A.add_argument('--y',type=float,default=1364)
A.add_argument('--remplacer',action='append',default=[],help='segment.mp4:K : ses images remplacent celles de la base à partir de l image K (pots refaits)')
A.add_argument('--sans-karaoke',dest='karaoke',action='store_false');A.add_argument('--ombre',default='3,4');A.add_argument('--flou',type=float,default=1.4);A.add_argument('--opacite',type=float,default=0.9)
A.add_argument('--fond-sombre',default='',help='sub_boxes.json (anciens sous-titres, repère 360x640, image -> x0,y0,x1,y1) : fond sombre arrondi')
A.add_argument('--produit',default='',help='plages a-b,c-d où le produit est à l image : fond serré autour des mots seulement')
A.add_argument('--fond-opacite',type=float,default=0.8);A.add_argument('--marge',default='26,16');A.add_argument('--rayon',type=int,default=22)
A.add_argument('--depuis',type=int,default=0,help='n écrire que les images à partir de celle-ci (essai)')
a=A.parse_args();W,H=1080,1920
R=json.load(open(a.fiche))['rendu']
# --- cartes de sous-titres : entrées karaoké regroupées par fenêtre, puis fenêtres consécutives au même texte fusionnées
fen={}
for t in R['textes']:
    if not t.get('karaoke'):continue
    fen.setdefault(tuple(t['images']),[]).append(t)
cartes=[]  # [début, fin, lignes = ((texte, couleur), ...) par ligne]
for (i0,i1),L in sorted(fen.items()):
    ys=sorted({round(t['y'],1) for t in L})
    lignes=tuple(tuple((w['lignes'][0],tuple(w.get('couleur',[255,255,255])) if a.karaoke else (255,255,255)) for w in sorted([t for t in L if round(t['y'],1)==y],key=lambda t:t['x'])) for y in ys)
    if cartes and cartes[-1][2]==lignes and i0-cartes[-1][1]<=3:cartes[-1][1]=i1
    else:cartes.append([i0,i1,lignes])
for k in range(len(cartes)-1):  # combler les petits trous entre deux cartes (pas de clignotement)
    if 0<cartes[k+1][0]-cartes[k][1]<=4:cartes[k][1]=cartes[k+1][0]-1
json.dump([[c[0],c[1],[' '.join(m for m,_ in l) for l in c[2]]] for c in cartes],open(os.path.splitext(a.sortie)[0]+'_cartes.json','w'),ensure_ascii=False,indent=0)
F={}
def police(s):
    if s not in F:F[s]=ImageFont.truetype(a.police,s)
    return F[s]
dx,dy=map(float,a.ombre.split(','))
def carte_calque(lignes):
    """lignes : ((texte, couleur), ...) ; karaoké : le mot dit en couleur (fiche), le reste en blanc, même ombre décalée."""
    s=a.taille;txt=[' '.join(m for m,_ in l) for l in lignes]
    while max(police(s).getlength(l) for l in txt)>1000 and s>36:s-=1
    f=police(s);pas=a.pas*s/a.taille;y0=a.y-pas*(len(lignes)-1)/2;esp=f.getlength(' ')
    tx=Image.new('RGBA',(W,H),(0,0,0,0));sh=Image.new('RGBA',(W,H),(0,0,0,0));dt,ds=ImageDraw.Draw(tx),ImageDraw.Draw(sh)
    for n,(l,t) in enumerate(zip(lignes,txt)):
        x=W/2-f.getlength(t)/2;y=y0+n*pas
        for m,c in l:
            ds.text((x+dx,y+dy),m,font=f,fill=(0,0,0,int(255*a.opacite)),anchor='lm')
            dt.text((x,y),m,font=f,fill=(*c,255),anchor='lm');x+=f.getlength(m)+esp
    sh=sh.filter(ImageFilter.GaussianBlur(a.flou))
    return Calque(Image.alpha_composite(sh,tx))
def boite_texte(lignes):
    s=a.taille;txt=[' '.join(m for m,_ in l) for l in lignes]
    while max(police(s).getlength(l) for l in txt)>1000 and s>36:s-=1
    f=police(s);pas=a.pas*s/a.taille;y0=a.y-pas*(len(lignes)-1)/2;bx=[]
    for n,t in enumerate(txt):
        x=W/2-f.getlength(t)/2;y=y0+n*pas;l_,t_,r_,b_=f.getbbox(t,anchor='lm');bx.append((x+l_,y+t_,x+r_+dx,y+b_+dy))
    b=np.array(bx);return [b[:,0].min(),b[:,1].min(),b[:,2].max(),b[:,3].max()]
acc=[t for t in R['textes'] if not t.get('karaoke')]
FOND={}  # image -> boîte du fond (x0,y0,x1,y1)
if a.fond_sombre:
    SB={int(k):[v*3 for v in b] for k,b in json.load(open(a.fond_sombre)).items()}  # 360x640 -> 1080x1920
    PR=set()
    for p_ in filter(None,a.produit.split(',')):
        u,v=map(int,p_.split('-'));PR.update(range(u,v+1))
    # ancien sous-titre encore là alors que la carte française est finie (ou pas commencée) : la carte la plus proche
    # reste affichée (ou arrive plus tôt), 20 images au plus, pour ne jamais montrer une barre vide (MB1470, 03/12/2026)
    cv=set(o for c in cartes for o in range(c[0],c[1]+1));g=[o for o in sorted(SB) if o not in cv and o not in PR];runs=[]
    for o in g:
        if runs and o-runs[-1][1]<=1:runs[-1][1]=o
        else:runs.append([o,o])
    for g0,g1 in runs:
        pv=[c for c in cartes if c[1]<g0];nx=[c for c in cartes if c[0]>g1]
        dp=g0-pv[-1][1] if pv else 10**6;dn=nx[0][0]-g1 if nx else 10**6
        if dn<dp and dn<=20:nx[0][0]=g0
        elif dp<=20:pv[-1][1]=g1
    mx,my=map(int,a.marge.split(','));BC=[]
    for i0,i1,l in cartes:
        b=boite_texte(l);jaune=any(c==(255,212,0) for li in l for _,c in li)
        serre=jaune or any(o in PR for o in range(i0,i1+1))
        if not serre:
            for o in range(i0,i1+1):
                if o in SB:v=SB[o];b=[min(b[0],v[0]-8),min(b[1],v[1]-8),max(b[2],v[2]+8),max(b[3],v[3]+8)]
        bb=(int(max(0,b[0]-mx)),int(max(0,b[1]-my)),int(min(W,b[2]+mx)),int(min(H,b[3]+my)));BC.append((i0,i1,bb))
        for o in range(i0,i1+1):FOND[o]=bb
    # anciens sous-titres sans sous-titre français (courts) : fond vide, celui de la carte voisine
    for o in sorted(SB):
        if o in FOND or o in PR:continue
        prv=[c for c in BC if c[1]<o and o-c[1]<=20];nxt=[c for c in BC if c[0]>o and c[0]-o<=20]
        if prv:FOND[o]=prv[-1][2]
        elif nxt:FOND[o]=nxt[0][2]
        else:v=SB[o];FOND[o]=(v[0]-8-mx,v[1]-8-my,v[2]+8+mx,v[3]+8+my)
def masque_fond(bb):
    x0,y0,x1,y1=bb;mk=Image.new('L',(x1-x0,y1-y0),0);ImageDraw.Draw(mk).rounded_rectangle([0,0,x1-x0-1,y1-y0-1],radius=a.rayon,fill=255)
    return (np.asarray(mk.filter(ImageFilter.GaussianBlur(0.8)),np.float32)/255*a.fond_opacite)[...,None]
cache={}
def cal(k,f):
    if k not in cache:cache[k]=f()
    return cache[k]
def poser(o,fr):
    if o in FOND:
        x0,y0,x1,y1=bb=FOND[o];m=cal(('f',bb),lambda bb=bb:masque_fond(bb));fr[y0:y1,x0:x1]*=(1-m)
    for k,p in enumerate(R.get('patches',[])):
        if p['images'][0]<=o<=p['images'][1]:
            x0,y0,x1,y1=p['rect'];rem=np.array(p['remplir'],np.float32)
            if p.get('rayon'):
                m=cal(('m',k),lambda:(np.asarray((lambda mk:(ImageDraw.Draw(mk).rounded_rectangle([0,0,x1-x0-1,y1-y0-1],radius=p['rayon'],fill=255),mk)[1])(Image.new('L',(x1-x0,y1-y0),0)),np.float32)/255)[...,None])
                fr[y0:y1,x0:x1]=fr[y0:y1,x0:x1]*(1-m)+rem*m
            else:fr[y0:y1,x0:x1]=rem
            cal(('p',k),lambda p=p:patch_calque(W,H,p)).pose(fr)
    for k,t in enumerate(acc):
        if t['images'][0]<=o<=t['images'][1]:
            cal(('a',k),lambda t=t:texte_ombre(W,H,t['lignes'],t['y'],t.get('taille',46),t.get('graisse',700),tuple(t.get('couleur',[255,255,255])),tuple(t.get('couleur_ombre',[0,0,0])),tuple(t.get('decalage',[1,2])),t.get('flou',2.0),t.get('trait',3),t.get('x'),t.get('interligne',1.08),t.get('largeur',590),t.get('police'))).pose(fr)
    for i0,i1,l in cartes:
        if i0<=o<=i1:cal(('c',l),lambda l=l:carte_calque(l)).pose(fr)
    return fr
test=[int(x) for x in a.test.split(',')] if a.test else None
q=subprocess.Popen(['ffmpeg','-v','error','-i',a.base,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
if not test:
    enc=['-c:v','libx264','-qp','0','-preset','ultrafast','-pix_fmt','yuv444p'] if a.sans_perte else ['-c:v','libx264','-preset','slow','-crf',str(a.crf),'-profile:v','high','-pix_fmt','yuv420p','-movflags','+faststart']
    w=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-',*enc,a.sortie],stdin=subprocess.PIPE)
SEG=[]
for r_ in a.remplacer:
    f_,k_=r_.rsplit(':',1);SEG.append([int(k_),f_,None])
def lire_seg(f_):
    p_=subprocess.Popen(['ffmpeg','-v','error','-i',f_,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    while len(x_:=p_.stdout.read(W*H*3))==W*H*3:yield x_
REMP={k:r['image'] for r in R.get('remplacements',[]) for k in range(r['images'][0],r['images'][1]+1)}  # image abîmée -> autre image (ex. 7586 -> 7587)
i=0;nrem=0;avance=[]
while True:
    b=avance.pop(0) if avance else q.stdout.read(W*H*3)
    if len(b)<W*H*3:break
    if a.debut+i in REMP and REMP[a.debut+i]>a.debut+i:  # image suivante : lue d'avance
        while len(avance)<REMP[a.debut+i]-(a.debut+i):avance.append(q.stdout.read(W*H*3))
        if len(avance[-1])==W*H*3:b=avance[-1]
    o=a.debut+i;i+=1
    for sg in SEG:
        if o==sg[0]:sg[2]=lire_seg(sg[1])
        if sg[2] is not None:
            x_=next(sg[2],None)
            if x_ is None:sg[2]=None
            else:b=x_;nrem+=1
    if o>a.fin:break
    if test and o>max(test):break
    if test and o not in test:continue
    if o<a.depuis:continue
    fr=poser(o,np.frombuffer(b,np.uint8).reshape(H,W,3).astype(np.float32))
    fr=np.clip(fr+0.5,0,255).astype(np.uint8)
    if test:Image.fromarray(fr).save(os.path.splitext(a.sortie)[0]+f'_{o}.png')
    else:w.stdin.write(fr.tobytes())
if not test:w.stdin.close();w.wait()
print('images',i,'cartes',len(cartes),'remplacées',nrem)
