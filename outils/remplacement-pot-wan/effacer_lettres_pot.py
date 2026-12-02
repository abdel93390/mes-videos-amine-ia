"""Efface les fausses lettres écrites par l'IA sur le pot (LaMa), images déjà étalonnées (npy BGR).
Usage : effacer_lettres_pot.py entree.npy sortie.npy mode a b [apercu.jpg]
  mode 'blanc_sur_rose' : lettres claires dans l'étiquette rose ; 'rose_sur_blanc' : lettres roses fines sur le blanc du pot."""
import sys, os, numpy as np, cv2, torch
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from rose_marque import masque_pots
from lettres_pot import masque_lettres, masque_bloc_texte
torch.set_num_threads(os.cpu_count())
ent,sor,mode,a,b=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4]),int(sys.argv[5]); ap=sys.argv[6] if len(sys.argv)>6 else None
X=np.load(ent); Y=X.copy(); n=len(X)
def m_rose_sur_blanc(f,zone):
    L=cv2.cvtColor(f,cv2.COLOR_BGR2LAB).astype(np.float32); a_=L[...,1]-128; b_=L[...,2]-128; ang=np.degrees(np.arctan2(b_,a_))
    fort=((a_>15)&(ang>-25)&(ang<35)&(zone>0)).astype(np.uint8)
    rose=((a_>6)&(ang>-30)&(ang<40)&(zone>0)).astype(np.uint8)
    bande=cv2.dilate(cv2.morphologyEx(fort,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(71,71))),np.ones((3,3),np.uint8))
    if bande.sum()==0: return np.zeros_like(bande)
    bx=np.where(bande>0)[1].mean()
    l=((rose>0)&(bande==0)).astype(np.uint8); l=cv2.morphologyEx(l,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    n,lab,st,cen=cv2.connectedComponentsWithStats(l); keep=np.zeros(n,bool)
    keep[1:]=(st[1:,4]>1500)&(cen[1:,0]<bx)   # lettres : grosses taches du côté du fond du pot (pas les pointes de la bande)
    l=keep[lab].astype(np.uint8)
    return cv2.dilate(l,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(25,25)))   # bord de la bande compris : LaMa le redessine net
M=[]
for k in range(n):
    if not (a<=k<=b): M.append(np.zeros(X.shape[1:3],np.uint8)); continue
    z=cv2.dilate((masque_pots(X[k])>0.3).astype(np.uint8),np.ones((15,15),np.uint8))
    M.append(masque_lettres(X[k],z) if mode=='blanc_sur_rose' else masque_bloc_texte(X[k],z) if mode=='bloc' else m_rose_sur_blanc(X[k],z))
M=np.array(M); M2=M.copy()
for k in range(n): M2[k]=np.maximum.reduce([M[max(k-1,0)],M[k],M[min(k+1,n-1)]]) if a<=k<=b else M[k]
lama=torch.jit.load(os.path.expanduser('~/.cache/effaceur/big-lama.pt'),map_location='cpu').eval(); pad=80
for k in range(n):
    m=M2[k]>0
    if not m.any(): continue
    ys,xs=np.where(m); y0,y1=max(0,ys.min()-pad),min(X.shape[1],ys.max()+1+pad); x0,x1=max(0,xs.min()-pad),min(X.shape[2],xs.max()+1+pad)
    C=cv2.cvtColor(X[k,y0:y1,x0:x1],cv2.COLOR_BGR2RGB); mm=m[y0:y1,x0:x1]; h,w=mm.shape; hp,wp=(h+7)//8*8,(w+7)//8*8
    xin=np.pad(C,((0,hp-h),(0,wp-w),(0,0)),mode='symmetric'); mp=np.pad(mm.astype(np.float32),((0,hp-h),(0,wp-w)))
    with torch.inference_mode(): r=lama(torch.from_numpy(xin).permute(2,0,1)[None].float()/255,torch.from_numpy(mp)[None,None])
    r=cv2.cvtColor((r.clamp(0,1)*255).byte()[0].permute(1,2,0).numpy()[:h,:w],cv2.COLOR_RGB2BGR)
    al=np.maximum(cv2.GaussianBlur(mm.astype(np.float32),(5,5),0),mm*1.0)[...,None]
    Y[k,y0:y1,x0:x1]=(r*al+X[k,y0:y1,x0:x1]*(1-al)).astype(np.uint8)
np.save(sor,Y); print('effacé sur',int((M2.reshape(n,-1).max(1)>0).sum()),'images')
if ap:
    ks=np.linspace(a,b,6).astype(int); t=[]
    for k in ks:
        o=X[k].copy(); o[M2[k]>0]=(o[M2[k]>0]*0.4+np.array([0,255,0])*0.6).astype(np.uint8); t.append(np.vstack([o,Y[k]]))
    cv2.imwrite(ap,cv2.resize(np.hstack(t),None,fx=0.25,fy=0.25,interpolation=cv2.INTER_AREA))
