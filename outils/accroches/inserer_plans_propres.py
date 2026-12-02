"""Remplace des images d'une vidéo finie par d'autres plans DE LA MÊME vidéo, sans leurs sous-titres d'origine :
les sous-titres français (fiche.rendu.textes) des images empruntées sont effacés (masque exact du calque + LaMa),
puis ceux du nouveau moment sont reposés. Sortie : clip ffv1 des images a..b (le reste recopié de la vidéo).
Usage : inserer_plans_propres.py video.mp4 fiche.json a b sortie.mkv cible:source:n [cible:source:n ...] [apercu.jpg]"""
import sys, os, json, subprocess, numpy as np, cv2
# 3 étapes, car l'effaceur (torch) et le dessin des textes (PIL) sont dans deux environnements différents :
#   ETAPE=masques (env outils) -> ETAPE=lama (env effaceur) -> ETAPE=finir (env outils)
ETAPE=os.environ.get('ETAPE','masques'); TMP=os.environ.get('TMP_INSERER','inserer_tmp')
os.makedirs(TMP,exist_ok=True)
if ETAPE!='lama':
    sys.path.insert(0,'/home/user/amine-monteur-video-ia/amine/scripts')
    from rendu import texte_ombre
else:
    import torch; torch.set_num_threads(os.cpu_count())
av=sys.argv[1:]; V,fiche,A,B,sor=av[0],av[1],int(av[2]),int(av[3]),av[4]
ins=[tuple(map(int,x.split(':'))) for x in av[5:] if x.count(':')==2]; ap=[x for x in av[5:] if x.endswith('.jpg')]
T=json.load(open(fiche))['rendu']['textes']; W,H=1080,1920
def lire(a,b):
    r=subprocess.run(['ffmpeg','-v','error','-i',V,'-vf',f"select='between(n\\,{a}\\,{b})'",'-vsync','0','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return np.frombuffer(r,np.uint8).reshape(-1,H,W,3).copy()
cache={}
def calque(t):
    k=id(t)
    if k not in cache: cache[k]=texte_ombre(W,H,t['lignes'],t['y'],t.get('taille',46),t.get('graisse',700),tuple(t.get('couleur',[255,255,255])),tuple(t.get('couleur_ombre',[0,0,0])),tuple(t.get('decalage',[1,2])),t.get('flou',2.0),t.get('trait',3),t.get('x'),t.get('interligne',1.08),t.get('largeur',590),t.get('police'))
    return cache[k]
def masque(o):
    m=np.zeros((H,W),np.uint8)
    for t in T:
        if t['images'][0]<=o<=t['images'][1]:
            c=calque(t)
            if c.arr is not None: m[c.y0:c.y1,c.x0:c.x1]|=(c.arr[...,3]>6).astype(np.uint8)
    return m
def effacer(X,o0,M):
    lama=torch.jit.load(os.path.expanduser('~/.cache/effaceur/big-lama.pt'),map_location='cpu').eval()
    n=len(X); Y=X.copy(); pad=80
    for k in range(n):
        m=M[k]>0
        if not m.any(): continue
        ys,xs=np.where(m); a,b=max(0,ys.min()-pad),min(H,ys.max()+1+pad); c,d=max(0,xs.min()-pad),min(W,xs.max()+1+pad)
        C=X[k,a:b,c:d]; mm=m[a:b,c:d]; h,w=mm.shape; hp,wp=(h+7)//8*8,(w+7)//8*8
        xin=np.pad(C,((0,hp-h),(0,wp-w),(0,0)),mode='symmetric'); mp=np.pad(mm.astype(np.float32),((0,hp-h),(0,wp-w)))
        with torch.inference_mode(): r=lama(torch.from_numpy(xin).permute(2,0,1)[None].float()/255,torch.from_numpy(mp)[None,None])
        r=(r.clamp(0,1)*255).byte()[0].permute(1,2,0).numpy()[:h,:w]
        al=cv2.GaussianBlur(mm.astype(np.float32),(5,5),0); al=np.maximum(al,mm*1.0)[...,None]
        Y[k,a:b,c:d]=(r*al+C*(1-al)).astype(np.uint8)
    return Y, M
if ETAPE=='masques':
    for cible,source,n in ins:
        M=[masque(source+k) for k in range(n)]
        M=[cv2.dilate(np.maximum.reduce([M[max(k-1,0)],M[k],M[min(k+1,n-1)]]),np.ones((9,9),np.uint8)) for k in range(n)]
        np.save(f'{TMP}/m_{source}.npy',np.packbits(np.array(M)>0,axis=-1)); print('masques',source,n)
    sys.exit()
if ETAPE=='lama':
    for cible,source,n in ins:
        X=lire(source,source+n-1); M=np.unpackbits(np.load(f'{TMP}/m_{source}.npy'),axis=-1)[...,:W]
        Y,_=effacer(X,source,M); np.save(f'{TMP}/x_{source}.npy',X); np.save(f'{TMP}/y_{source}.npy',Y); print('effacé',source,n)
    sys.exit()
OUT=lire(A,B); assert len(OUT)==B-A+1
apx=[]
for cible,source,n in ins:
    X=np.load(f'{TMP}/x_{source}.npy'); Y=np.load(f'{TMP}/y_{source}.npy')
    OUT[cible-A:cible-A+n]=Y
    for k in (0,n//2,n-1): apx.append((X[k],Y[k]))
    print('plan',source,'->',cible,n,'images, sous-titres effacés')
# sous-titres du nouveau moment
nt=0
for i in range(len(OUT)):
    o=A+i
    if not any(c<=o<c+n for c,s,n in ins): continue
    a=OUT[i].astype(np.float32)
    for t in T:
        if t['images'][0]<=o<=t['images'][1]: calque(t).pose(a); nt+=1
    OUT[i]=np.clip(a,0,255).astype(np.uint8)
w=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','ffv1','-pix_fmt','bgr0',sor],stdin=subprocess.PIPE)
w.stdin.write(OUT.tobytes()); w.stdin.close(); w.wait(); print('écrit',sor,len(OUT),'images,',nt,'textes posés')
if ap:
    t=[np.hstack([x[1150:1900],y[1150:1900]]) for x,y in apx]
    cv2.imwrite(ap[0],cv2.cvtColor(cv2.resize(np.vstack([np.hstack(t[i:i+3]) for i in range(0,len(t),3)]),None,fx=0.35,fy=0.35),cv2.COLOR_RGB2BGR))
