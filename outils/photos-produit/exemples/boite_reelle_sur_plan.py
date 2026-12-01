# Plan cuisine : vraie boîte Betalia (photo nette, proportions gardées) à la place du flacon de la vidéo, image par image.
# Repère = étiquette rose du flacon de la vidéo (centre, largeur, bas) ; ce qui dépasse de l'ancien flacon (bouchon plus haut) est
# effacé avec LaMa ; lumière prise sur le blanc du flacon de la vidéo ; fondu d'entrée respecté.
import json,subprocess,numpy as np,cv2,torch
from scipy import ndimage
from scipy.signal import savgol_filter
K='/tmp/claude-0/-home-user/3cf70b3a-06b9-5045-9005-e7b0df59718c/scratchpad/kling/';HD='/home/user/amine-monteur-video-ia/travail/MYBEET/hd/'
W,H=1080,1920;A,B=7110,7183;X0,X1,Y0,Y1=780,1070,1250,1640
b=subprocess.run(['ffmpeg','-v','error','-i',HD+'ia_hd.mp4','-vf',f'select=between(n\\,{A}\\,{B})','-vsync','0','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
F=np.frombuffer(b,np.uint8).reshape(-1,H,W,3)
def etiq(img):
    z=img[Y0:Y1,X0:X1].astype(int);rose=(z[...,0]>100)&(z[...,1]<90)&(z[...,0]-z[...,1]>45)
    lab,n=ndimage.label(ndimage.binary_closing(rose,iterations=2))
    if n==0:return None
    sz=ndimage.sum(rose,lab,range(1,n+1));j=int(np.argmax(sz))+1
    if sz[j-1]<300:return None
    ys,xs=np.nonzero(lab==j);return xs.min()+X0,xs.max()+X0,ys.min()+Y0,ys.max()+Y0
ph=cv2.cvtColor(cv2.imread(K+'betalia_photo.png'),cv2.COLOR_BGR2RGB);zz=ph.astype(int)
rose=(zz[...,0]>150)&(zz[...,1]<90)&(zz[...,0]-zz[...,1]>70);rose[:300]=False
lab,n=ndimage.label(ndimage.binary_closing(rose,iterations=3));j=int(np.argmax(ndimage.sum(rose,lab,range(1,n+1))))+1
ys,xs=np.nonzero(lab==j);plx0,plx1,ply0,ply1=xs.min(),xs.max(),ys.min(),ys.max()
bl=(zz.min(2)>170)&(zz.max(2)-zz.min(2)<45);col=np.zeros(ph.shape[:2],bool);col[60:ply1+int(0.35*(plx1-plx0)),plx0-30:plx1+30]=True
m=ndimage.binary_closing((bl&col)|(lab==j),iterations=3);l2,_=ndimage.label(m);k=l2[(ply0+ply1)//2,(plx0+plx1)//2]
pm=ndimage.binary_opening(ndimage.binary_fill_holes(l2==k),iterations=4);ys,xs=np.nonzero(pm);pbot=ys.max();pcx=(plx0+plx1)/2;plw=plx1-plx0
print('photo : étiquette',plx0,plx1,ply0,ply1,'bas du flacon',pbot)
det=np.array([[np.nan]*4 if (r:=etiq(f) if f.mean()>40 else None) is None or not 90<=r[1]-r[0]<=135 else [(r[0]+r[1])/2,r[1]-r[0],r[2],r[3]] for f in F])
ok=~np.isnan(det[:,0]);i_=np.arange(len(det));print('étiquette trouvée sur',ok.sum(),'/',len(det))
a_,b_=i_[ok].min(),i_[ok].max()
for c in range(4):
    det[:,c]=np.interp(i_,i_[ok],det[ok,c])
    if b_-a_>=9:det[a_:b_+1,c]=savgol_filter(det[a_:b_+1,c],9,1)
lama=torch.jit.load('/tmp/claude-0/-home-user/3cf70b3a-06b9-5045-9005-e7b0df59718c/scratchpad/modeles/big-lama.pt',map_location='cpu').eval()
def efface(img,m,c=60):
    ys,xs=np.nonzero(m)
    if len(ys)==0:return img
    y0,y1,x0,x1=max(ys.min()-c,0),min(ys.max()+c,H),max(xs.min()-c,0),min(xs.max()+c,W)
    im=img[y0:y1,x0:x1].astype(np.float32)/255;mk=m[y0:y1,x0:x1].astype(np.float32);ph_,pw_=(-im.shape[0])%8,(-im.shape[1])%8
    imp=np.pad(im,((0,ph_),(0,pw_),(0,0)),mode='reflect');mkp=np.pad(mk,((0,ph_),(0,pw_)))
    with torch.no_grad():o=lama(torch.from_numpy(imp).permute(2,0,1)[None],torch.from_numpy(mkp)[None,None])[0].permute(1,2,0).numpy()[:im.shape[0],:im.shape[1]]*255
    r=img.astype(np.float32).copy();reg=r[y0:y1,x0:x1];reg[mk>0]=o[mk>0];return r
gain=None;res={};ordre=sorted(range(len(F)),key=lambda i:-F[i].mean())
for i in ordre:
    f=F[i];x=f.astype(np.float32)
    if f.mean()<=3:res[i]=f;continue
    cx,lw,lt,lb=det[i];s=lw*1.10/plw;bas=lb+0.10*lw
    Mt=np.float32([[s,0,cx-s*pcx],[0,s,bas-s*pbot]])
    pw=cv2.warpAffine(ph.astype(np.float32),Mt,(W,H),flags=cv2.INTER_AREA);mw=cv2.warpAffine(pm.astype(np.float32),Mt,(W,H),flags=cv2.INTER_LINEAR)
    vieux=np.zeros((H,W),bool);vieux[int(lt-0.75*lw):int(bas+4),int(cx-0.56*lw):int(cx+0.56*lw)+1]=True   # ancien flacon (avec marge)
    vieux&=~(cv2.erode((mw>0.5).astype(np.uint8),np.ones((5,5),np.uint8))>0)
    x=efface(x,ndimage.binary_dilation(vieux,iterations=2))
    if gain is None:   # lumière : blanc du bouchon de l'ancien flacon (image la plus claire) contre blanc de la photo
        fi=f.astype(int);cap=np.zeros((H,W),bool);cap[int(lt-0.65*lw):int(lt-0.1*lw),int(cx-0.35*lw):int(cx+0.35*lw)]=True
        cap&=(fi.min(2)>100)&(fi.max(2)-fi.min(2)<40);pi=pw.astype(int);wp=(mw>0.9)&(pi.min(2)>170)&(pi.max(2)-pi.min(2)<45)
        gain=np.median(x[cap],0)/np.maximum(np.median(pw[wp],0),1);ref_mean=f.mean();print('gain lumière',gain.round(3))
    pwp=cv2.GaussianBlur(pw*gain*(f.mean()/ref_mean),(0,0),0.5);mw=cv2.GaussianBlur(cv2.erode(mw,np.ones((3,3),np.uint8)),(0,0),0.8)
    x=x*(1-mw[...,None])+pwp*mw[...,None];res[i]=np.clip(x,0,255).astype(np.uint8)
out=[res[i] for i in range(len(F))]
pp=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-crf','10','-preset','medium','-pix_fmt','yuv420p',K+'cuisine_1080.mp4'],stdin=subprocess.PIPE)
for o in out:pp.stdin.write(o.tobytes())
pp.stdin.close();pp.wait();json.dump(list(range(A,B+1)),open(K+'cuisine_1080.json','w'))
c=[np.hstack([F[i][1280:1620,780:1060],out[i][1280:1620,780:1060]]) for i in (26,34,45,60,73,0)]
cv2.imwrite(K+'cuisine_controle.png',cv2.cvtColor(np.vstack([np.hstack(c[:3]),np.hstack(c[3:])]),cv2.COLOR_RGB2BGR))
