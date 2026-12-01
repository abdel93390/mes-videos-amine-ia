# Image de départ Kling pour la fin : scène agrandie en vertical (GPT Image, basse définition) mise en 1080x1920 et réduite à 0,9
# (place pour les pastilles en haut et le lien en bas), puis le flacon NET de la photo d'origine collé exactement à la place du flacon.
import numpy as np,cv2
from scipy import ndimage
K='/tmp/claude-0/-home-user/3cf70b3a-06b9-5045-9005-e7b0df59718c/scratchpad/kling/'
ext=cv2.cvtColor(cv2.imread(K+'gen/fin_gpt.png'),cv2.COLOR_BGR2RGB);org=cv2.cvtColor(cv2.imread(K+'betalia_photo.png'),cv2.COLOR_BGR2RGB)
W,H=1080,1920;S=0.9
e=cv2.resize(ext,(int(W*S),int(H*S)),interpolation=cv2.INTER_CUBIC)
oy=440-int(0.19*H*S)   # haut du bouchon vers y=440
ox=(W-e.shape[1])//2
can=cv2.copyMakeBorder(e,oy,H-oy-e.shape[0],ox,W-ox-e.shape[1],cv2.BORDER_REPLICATE)
band=np.ones((H,W),np.float32);band[oy:oy+e.shape[0],ox:ox+e.shape[1]]=0;band=cv2.GaussianBlur(band,(0,0),25)
can=(can*(1-band[...,None])+cv2.GaussianBlur(can,(0,0),18)*band[...,None]).astype(np.uint8)
def flacon(img):   # masque du flacon : étiquette rose (plus grande zone) + blanc du flacon collé à elle, dans sa colonne
    a=img.astype(int);H_,W_=a.shape[:2];rose=(a[...,0]>150)&(a[...,1]<90)&(a[...,0]-a[...,1]>70)
    lab,n=ndimage.label(ndimage.binary_closing(rose,iterations=3));j=int(np.argmax(ndimage.sum(rose,lab,range(1,n+1))))+1
    ys,xs=np.nonzero(lab==j);lx0,lx1,ly0,ly1=xs.min(),xs.max(),ys.min(),ys.max();w=lx1-lx0
    zone=np.zeros((H_,W_),bool);zone[max(0,int(ly0-0.66*w)):min(H_,int(ly1+0.35*w)),max(0,int(lx0-0.06*w)):min(W_,int(lx1+0.06*w))]=True
    blanc=(a.min(2)>165)&(a.max(2)-a.min(2)<45)
    m=ndimage.binary_closing((blanc|(lab==j))&zone,iterations=3);lab2,n2=ndimage.label(m);k=lab2[(ly0+ly1)//2,(lx0+lx1)//2]
    m=ndimage.binary_fill_holes(lab2==k);m=ndimage.binary_opening(m,iterations=4);return m,(lx0,ly0,lx1,ly1)   # repère = étiquette rose
mc,bc=flacon(can);mo,bo=flacon(org)
print('flacon dans la scène',bc,' dans la photo',bo)
sx=(bc[2]-bc[0])/(bo[2]-bo[0]);sy=(bc[3]-bc[1])/(bo[3]-bo[1])
Mt=np.float32([[sx,0,bc[0]-sx*bo[0]],[0,sy,bc[1]-sy*bo[1]]])
ow=cv2.warpAffine(org,Mt,(W,H),flags=cv2.INTER_LANCZOS4);mw=cv2.warpAffine(mo.astype(np.float32),Mt,(W,H),flags=cv2.INTER_LINEAR)
mw=cv2.GaussianBlur(cv2.erode(mw,np.ones((5,5),np.uint8)),(0,0),2.0)
out=(can*(1-mw[...,None])+ow*mw[...,None]).astype(np.uint8)
cv2.imwrite(K+'fin_depart.png',cv2.cvtColor(out,cv2.COLOR_RGB2BGR));print('échelles',round(sx,3),round(sy,3))
cv2.imwrite(K+'fin_depart_petit.png',cv2.cvtColor(cv2.resize(out,(540,960)),cv2.COLOR_RGB2BGR))
