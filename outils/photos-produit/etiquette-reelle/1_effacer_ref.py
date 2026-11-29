# Étape 1 : sur l'image de référence (10100, flacon en grand), efface les informations MyBeet de l'étiquette du VRAI flacon (LaMa),
# puis pose celles de Betalia (photo produit : même mise en page) enroulées sur le flacon, éclairées comme l'étiquette d'origine.
import os,sys,json,subprocess,numpy as np,cv2,torch
from scipy import ndimage
from PIL import Image
HD='/home/user/amine-monteur-video-ia/travail/MYBEET/hd';E=os.path.join(HD,'etiq');W,H=720,1280;REF=10100
b=subprocess.run(['ffmpeg','-v','error','-i',os.path.join(HD,'net_hd.mp4'),'-vf',f'select=eq(n\\,{REF})','-vsync','0','-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
img=np.frombuffer(b,np.uint8).reshape(H,W,3).copy();a=img.astype(int)
# étiquette d'origine : zone rose + bandeau blanc du bas
pk=(a[...,0]>105)&(a[...,1]<85)&(a[...,0]-a[...,1]>60);pk=ndimage.binary_opening(pk,iterations=2)
lab,n=ndimage.label(pk);j=int(np.argmax(ndimage.sum(pk,lab,range(1,n+1))))+1;rose=ndimage.binary_fill_holes(ndimage.binary_closing(lab==j,iterations=6))
ys,xs=np.nonzero(rose);X0,X1,Y0,Y1=xs.min(),xs.max(),ys.min(),ys.max();Wl=X1-X0
# bandeau blanc : sous le rose, entre les bords de l'étiquette (jusqu'au bas du rose sur les côtés)
blanc=(a.min(2)>150);pan=np.zeros((H,W),bool);pan[Y0+int(0.55*(Y1-Y0)):Y1+int(0.12*Wl),X0+4:X1-4]=True
pan&=ndimage.binary_closing(~ndimage.binary_dilation(lab==j,iterations=1)&(blanc|(a.min(2)>60)),iterations=3)
pan=ndimage.binary_fill_holes(pan)
lab2,n2=ndimage.label(pan);k2=int(np.argmax(ndimage.sum(pan,lab2,range(1,n2+1))))+1;pan=lab2==k2
py,px=np.nonzero(pan);print('rose',X0,X1,Y0,Y1,'bandeau',px.min(),px.max(),py.min(),py.max())
# informations du concurrent à effacer
G=a[...,1].astype(np.float32);fond=ndimage.percentile_filter(G,20,size=41)   # vert du fond rose autour (le texte blanc a beaucoup de vert)
txt_rose=ndimage.binary_dilation(rose,iterations=2)&(G>fond+28)&(ys.min()+0*G<1e9)
txt_rose=ndimage.binary_fill_holes(ndimage.binary_closing(txt_rose,iterations=2))   # pastille entière, trous des lettres
txt_rose=ndimage.binary_dilation(txt_rose,iterations=5)&ndimage.binary_dilation(rose,iterations=3)&~pan
txt_pan=pan&(a.min(2)<190);txt_pan=ndimage.binary_dilation(txt_pan,iterations=3)&ndimage.binary_erosion(pan,iterations=2)
masque=txt_rose|txt_pan
lama=torch.jit.load('/tmp/claude-0/-home-user/3cf70b3a-06b9-5045-9005-e7b0df59718c/scratchpad/modeles/big-lama.pt',map_location='cpu').eval()
c=40;y0,y1,x0,x1=max(Y0-c,0),min(Y1+int(0.2*Wl)+c,H),max(X0-c,0),min(X1+c,W)
im=img[y0:y1,x0:x1].astype(np.float32)/255;mk=masque[y0:y1,x0:x1].astype(np.float32)
ph,pw=(-im.shape[0])%8,(-im.shape[1])%8;imp=np.pad(im,((0,ph),(0,pw),(0,0)),mode='reflect');mkp=np.pad(mk,((0,ph),(0,pw)))
with torch.no_grad():o=lama(torch.from_numpy(imp).permute(2,0,1)[None],torch.from_numpy(mkp)[None,None])[0].permute(1,2,0).numpy()[:im.shape[0],:im.shape[1]]*255
propre=img.copy().astype(np.float32);reg=propre[y0:y1,x0:x1];reg[mk>0]=o[mk>0]
np.save(os.path.join(E,'propre.npy'),propre.astype(np.uint8));np.save(os.path.join(E,'zones.npy'),np.stack([rose,pan,masque]))
json.dump({'X0':int(X0),'X1':int(X1),'Y0':int(Y0),'Y1':int(Y1),'pan':[int(px.min()),int(px.max()),int(py.min()),int(py.max())]},open(os.path.join(E,'geo.json'),'w'))
cv2.imwrite(os.path.join(E,'propre.png'),cv2.cvtColor(np.hstack([img[y0:y1,x0:x1],propre[y0:y1,x0:x1].astype(np.uint8)]),cv2.COLOR_RGB2BGR))
