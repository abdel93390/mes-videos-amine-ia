"""MB1470 plan D (4:04-4:13) : pot posé sur la table -> pot net de l'image GPT Image 2 (corrigée), collé sur le vrai plan,
calé sur la caméra (ECC affine, lissé), couleurs calées dans un anneau, fondu d'entrée quand la main lâche le pot."""
import cv2,numpy as np,subprocess,sys
F=np.load('kieD2.npy',mmap_mode='r');REF=150;A=int(sys.argv[1]) if len(sys.argv)>1 else 56;FONDU=6
v=np.asarray(F[REF]).astype(np.float32)
g=cv2.resize(cv2.imread('gpt_corrige.png'),(1080,1920),interpolation=cv2.INTER_AREA).astype(np.float32)
PX0,PY0,PX1,PY1=140,1320,430,1690   # boîte des pots
gr=lambda im:cv2.GaussianBlur(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),(0,0),2)
mk=np.zeros((1920,1080),np.uint8);mk[900:1920,0:1080]=255;mk[PY0-40:PY1+40,PX0-40:PX1+40]=0
Wg=np.eye(2,3,dtype=np.float32)
cc,Wg=cv2.findTransformECC(gr(v),gr(g),Wg,cv2.MOTION_AFFINE,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,300,1e-7),mk,5)
print('calage GPT -> plan : corrélation',round(cc,4),Wg.round(4).tolist())
gw=cv2.warpAffine(g,Wg,(1080,1920),flags=cv2.INTER_LANCZOS4+cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REFLECT)
cv2.imwrite('gpt_cale.png',gw.astype(np.uint8))
# nouveau pot ramené à la taille et à la place de l'ancien (sinon il « grandit » au passage), pied sur le pied
mn=np.load('m_nouveau.npy');mo=np.load('m_ancien.npy')
def geo(im,m):
    hsv=cv2.cvtColor(im.astype(np.uint8),cv2.COLOR_BGR2HSV);r=((hsv[...,0]>=150)|(hsv[...,0]<=4))&(hsv[...,1]>110)&(m>0)
    xr=np.nonzero(r)[1];ys=np.nonzero(m)[0];return xr.min(),xr.max(),ys.min(),ys.max()
o=geo(v,mo);nw=geo(gw,mn);ech=((o[1]-o[0])/(nw[1]-nw[0])+(o[3]-o[2])/(nw[3]-nw[2]))/2
bx,by=(nw[0]+nw[1])/2,nw[3];ox,oy=(o[0]+o[1])/2,o[3]
Ms=np.float32([[ech,0,ox-ech*bx],[0,ech,oy-ech*by]]);print('échelle du nouveau pot',round(ech,3),'pied',(bx,by),'->',(ox,oy))
gs=cv2.warpAffine(gw,Ms,(1080,1920),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_REFLECT)
ms=(cv2.warpAffine(mn.astype(np.float32),Ms,(1080,1920),flags=cv2.INTER_LINEAR)>0.5).astype(np.uint8)
# fond sous l'ancien pot (bords qui dépasseraient) : bouché à partir des alentours
mod=cv2.dilate(mo,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))
fond=cv2.inpaint(v.astype(np.uint8),mod,9,cv2.INPAINT_TELEA).astype(np.float32)
x_,y_,w_,h_=cv2.boundingRect(ms);om=np.zeros_like(ms);cv2.ellipse(om,(x_+w_//2,y_+h_-2),(w_//2+10,9),0,0,360,1,-1)
an_=cv2.GaussianBlur(cv2.dilate(ms,np.ones((3,3),np.uint8)).astype(np.float32),(0,0),1.2)[...,None]
m=((mod|ms|om)>0).astype(np.uint8)
al=np.maximum(cv2.GaussianBlur(m.astype(np.float32),(0,0),1.5)*(1-cv2.GaussianBlur(om.astype(np.float32),(0,0),4)*0.0),0)
x,y,w,h=cv2.boundingRect(m);print('zone collée',x,y,x+w,y+h,int(m.sum()),'px')
ring=(cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(61,61)))>0)&(m==0)
gain=v[ring].mean(0)/np.maximum(gw[ring].mean(0),1);print('gain couleur',gain.round(3))
pot=cv2.GaussianBlur(gs,(0,0),0.6)*gain.astype(np.float32)
# ombre de contact : assombrit doucement la table sous le pied
omb=cv2.GaussianBlur(om.astype(np.float32),(0,0),4)[...,None]*(1-an_)
gc=(fond*(1-an_)+pot*an_)*(1-0.35*omb)
vis=v.copy();vis[...,2]=np.maximum(vis[...,2],al*255);cv2.imwrite('masque_vis.jpg',vis[PY0-80:PY1+80,PX0-80:PX1+80])
# mouvement de caméra : ECC affine sur le bas gauche (couverture, accoudoir, tasse, table), hors pots et mains
mc=np.zeros((1920,1080),np.uint8);mc[1150:1920,0:340]=255;mc[cv2.dilate(m,np.ones((41,41),np.uint8))>0]=0
gref=gr(v);mes={}
for n in range(A,len(F)):
    Wn=np.eye(2,3,dtype=np.float32)
    try:
        c_,Wn=cv2.findTransformECC(gref,gr(np.asarray(F[n]).astype(np.float32)),Wn,cv2.MOTION_AFFINE,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,200,1e-6),mc,5)
        if c_>0.9:mes[n]=Wn.ravel()
    except cv2.error:pass
ns=np.array(sorted(mes));print('mesurées',len(ns),'sur',len(F)-A)
toutes=np.array([mes[ns[np.argmin(np.abs(ns-k))]] for k in range(A,len(F))])
pad=np.concatenate([toutes[:2],toutes,toutes[-2:]]);liss=np.stack([pad[i:i+5].mean(0) for i in range(len(toutes))])
C0=np.array([285,1500,1],np.float32)
print('déplacement au pot :',[(k,*(liss[k-A].reshape(2,3)@C0-C0[:2]).round(1)) for k in range(A,len(F),25)])
wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1920','-r','30','-i','-',
    '-c:v','libx264','-qp','0','-preset','ultrafast','-pix_fmt','yuv444p','table_seg.mp4'],stdin=subprocess.PIPE)
for n in range(len(F)):
    f=np.asarray(F[n]).astype(np.float32)
    if n>=A:
        Wn=liss[n-A].astype(np.float32).reshape(2,3)
        pg=cv2.warpAffine(gc,Wn,(1080,1920),flags=cv2.INTER_LANCZOS4)
        an=cv2.warpAffine(al,Wn,(1080,1920),flags=cv2.INTER_LINEAR)[...,None]*min(1,(n-A+1)/FONDU)
        f=f*(1-an)+pg*an
        if n in (A,A+4,A+8,100,150,200,259):cv2.imwrite(f'colle_{n}.png',np.clip(f+0.5,0,255).astype(np.uint8))
    wr.stdin.write(np.clip(f+0.5,0,255).astype(np.uint8).tobytes())
wr.stdin.close();wr.wait();print('ok table_seg.mp4')
