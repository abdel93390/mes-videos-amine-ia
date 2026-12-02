"""base.mkv (temps de l'original) -> courbe de couleur v11 -> rose de la marque sur les pots -> sous-titres français v11 -> fin.mkv
Usage : finir_clip2.py entree a0 sortie [planche.jpg] [--sans-rose a-b,...]"""
import os, sys, json, numpy as np, cv2, subprocess
sys.path.insert(0,'/home/user/amine-monteur-video-ia/amine/scripts'); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from rendu import texte_ombre
from rose_marque import masque_pots, recolorer
av=sys.argv[1:]; sans=[]; colleurs=[]
if '--coller' in av:
    i=av.index('--coller'); K=json.load(open(av[i+1])); del av[i:i+2]
    from coller_etiquette import Colleur
    _lut=np.load(os.environ['COURBE']); _ph=cv2.imread(K['photo']); _phl=np.stack([cv2.LUT(_ph[...,c],_lut[c]) for c in range(3)],-1)
    for c in K['plans']: colleurs.append((c['images'],Colleur(_phl,c['poly_photo'],c['pts_photo'],c['pts_ref'],c['ref'],c['suivi'],c['images'],flou=c.get('flou',1.0))))
if '--sans-rose' in av: i=av.index('--sans-rose'); sans=[tuple(map(int,r.split('-'))) for r in av[i+1].split(',')]; del av[i:i+2]
ent,a0,sor=av[0],int(av[1]),av[2]; ap=av[3] if len(av)>3 else None
T=json.load(open(os.environ['FICHE']))['rendu']['textes']
lut=np.load(os.environ['COURBE'])
raw=subprocess.run(['ffmpeg','-v','error','-i',ent,'-f','rawvideo','-pix_fmt','bgr24','-'],capture_output=True).stdout
X=np.frombuffer(raw,np.uint8).reshape(-1,1920,1080,3); L=len(X)
G=[np.stack([cv2.LUT(X[i][...,c],lut[c]) for c in range(3)],-1) for i in range(L)]
Ms=[]
for i in range(L):
    if any(a<=i<=b for a,b in sans): Ms.append(np.zeros((1920,1080),np.float32)); continue
    Ms.append(masque_pots(G[i]))
Ms=np.array(Ms)
cache={}
def calque(t):
    k=(t['images'][0],tuple(t['lignes']),t['x'],t['y'],tuple(t.get('couleur',[255,255,255])))
    if k not in cache: cache[k]=texte_ombre(1080,1920,t['lignes'],t['y'],t.get('taille',46),t.get('graisse',700),tuple(t.get('couleur',[255,255,255])),tuple(t.get('couleur_ombre',[0,0,0])),tuple(t.get('decalage',[1,2])),t.get('flou',2.0),t.get('trait',3),t.get('x'),t.get('interligne',1.08),t.get('largeur',590),t.get('police'))
    return cache[k]
out=np.empty_like(X); nt=0
for i in range(L):
    M=Ms[max(0,i-2):i+3].mean(0)   # lissé dans le temps : pas de clignotement
    g=recolorer(G[i],M)
    for (ca,cb),col in colleurs:
        if ca<=i<=cb: g=col.poser(g,i)
    a=cv2.cvtColor(g,cv2.COLOR_BGR2RGB).astype(np.float32); o=a0+i
    for t in T:
        if t['images'][0]<=o<=t['images'][1]: calque(t).pose(a); nt+=1
    out[i]=cv2.cvtColor(np.clip(a,0,255).astype(np.uint8),cv2.COLOR_RGB2BGR)
w=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1920','-r','30','-i','-','-c:v','ffv1','-pix_fmt','bgr0',sor],stdin=subprocess.PIPE); w.stdin.write(out.tobytes()); w.stdin.close(); w.wait()
print('écrit',sor,L,'images,',nt,'textes posés')
if ap:
    ks=np.linspace(0,L-1,min(L,12)).astype(int)
    cv2.imwrite(ap,np.hstack([cv2.resize(out[k],(240,427),interpolation=cv2.INTER_AREA) for k in ks]))
