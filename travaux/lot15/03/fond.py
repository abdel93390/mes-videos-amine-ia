import numpy as np,cv2,glob,sys
sys.path.insert(0,'/tmp/claude-0/s/207627840059/scratchpad/main/outils/effacer-objets')
from effacer_objets import Lama
M=np.load('dec/M.npy'); fs=sorted(glob.glob('dec/fr/*.jpg')); F=np.stack([cv2.imread(f) for f in fs])
k=np.ones((7,7),np.uint8)
Md=np.stack([cv2.dilate(m.astype(np.uint8),k) for m in M]).astype(bool)
A=F.astype(np.float32); A[Md]=np.nan
plate=np.nanmedian(A,axis=0); hole=np.isnan(plate[...,0]); plate=np.nan_to_num(plate).astype(np.uint8)
D=np.zeros((1280,720),np.uint8)
def poly(a): cv2.fillPoly(D,[np.array(a,np.int32)],1)
# chaussettes
poly([(92,332),(128,338),(166,378),(150,420),(140,520),(105,524),(66,460),(82,420),(92,372)])
poly([(248,328),(272,332),(298,368),(290,400),(264,486),(228,492),(206,460),(236,400),(240,360)])
poly([(466,332),(486,336),(528,375),(508,415),(498,508),(462,508),(424,450),(456,405),(454,360)])
poly([(634,330),(652,332),(690,378),(668,420),(658,522),(624,524),(586,462),(610,425),(620,375)])
# sapins
poly([(0,600),(35,618),(70,720),(100,860),(92,900),(70,968),(0,978)])
poly([(720,590),(702,602),(672,700),(652,780),(662,840),(685,885),(720,895)])
D=cv2.dilate(D,np.ones((9,9),np.uint8))
lama=Lama('/root/.cache/effaceur/big-lama.pt')
L=lambda im,m: cv2.cvtColor(np.asarray(lama(cv2.cvtColor(im,cv2.COLOR_BGR2RGB),m)),cv2.COLOR_RGB2BGR)
plate=np.where(hole[...,None],L(plate,hole),plate)
clean=np.where(D[...,None]>0,L(plate,D>0),plate)
box=np.zeros_like(D); cv2.rectangle(box,(55,315),(700,545),1,-1)
for passe in range(3):
    h=cv2.cvtColor(clean,cv2.COLOR_BGR2HSV); red=((h[...,0]<9)|(h[...,0]>168))&(h[...,1]>120)&(h[...,2]>45)&(box>0)
    red=cv2.dilate(red.astype(np.uint8),np.ones((13,13),np.uint8))>0
    print('rouge',int(red.sum()))
    if not red.any(): break
    clean=np.where(red[...,None],L(clean,red),clean); D=np.maximum(D,red.astype(np.uint8))
cv2.imwrite('dec/clean.png',clean)
soft=cv2.GaussianBlur(D.astype(np.float32),(0,0),1.5)
out=[]
for i,f in enumerate(F):
    pm=cv2.GaussianBlur(cv2.dilate(M[i].astype(np.uint8),np.ones((3,3),np.uint8)).astype(np.float32),(0,0),0.8)
    a=(soft*(1-pm))[...,None]
    out.append((f*(1-a)+clean*a).astype(np.uint8))
np.save('dec/out.npy',np.stack(out))
cv2.imwrite('dec/chk.jpg',np.hstack([F[44],out[44],out[0],out[100]]))
