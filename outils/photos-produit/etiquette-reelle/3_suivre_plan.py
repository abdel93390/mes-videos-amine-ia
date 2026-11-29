# Étape 3 : pose l'étiquette refaite (image 10100) sur chaque image du plan de fin (9871-10109) en suivant le VRAI flacon :
# homographie image de référence -> image (points SIFT sur l'étiquette d'origine + affinage ECC, de proche en proche),
# lumière de l'image (gain mesuré sur le rose vierge), finesse de l'image (flou si l'étiquette est petite), doigts gardés, flou de bougé.
import os,sys,json,subprocess,numpy as np,cv2
from scipy import ndimage
HD='/home/user/amine-monteur-video-ia/travail/MYBEET/hd';E=os.path.join(HD,'etiq');sys.path.insert(0,HD);sys.argv=[sys.argv[0]]
import montage_hd as M
sys.path.insert(0,E);import fin_offre as FO
from PIL import Image
S_=M.S;Z=M.Z;A0,A1,REF=9871,10109,10100
F=M.images(10000,10020).astype(int);r0,r1,c0,c1=Z(60,112,40,320);b0,b1=Z(112,150);l0,l1,m0,m1=Z(518,562,95,265)
M.REF_F['n1']=float(np.median([((f[r0:r1,c0:c1,0]>150)&(f[r0:r1,c0:c1,1]<90)&(f[r0:r1,c0:c1,2]<120)).sum() for f in F]))
M.REF_F['n2']=float(np.median([M.bord_blanc(f.astype(np.float32),b0,b1,c0,c1).sum() for f in F]))
M.REF_F['n3']=float(np.median([((f[l0:l1,m0:m1,0]>200)&(f[l0:l1,m0:m1,1]>170)&(f[l0:l1,m0:m1,2]<110)).sum() for f in F]))
N=M.images(A0,A1,os.path.join(HD,'net_hd.mp4'));H,W=N.shape[1:3]
pat=np.load(os.path.join(E,'ref_betalia.npy')).astype(np.float32);propre=np.load(os.path.join(E,'propre.npy')).astype(np.float32)
rose,pan,masque=np.load(os.path.join(E,'zones.npy'));zone=np.load(os.path.join(E,'ref_zone.npy'))
zone=ndimage.binary_dilation(zone|rose|pan,iterations=2);zf=cv2.GaussianBlur(zone.astype(np.float32),(0,0),1.0)
fond=(rose&~masque).astype(np.uint8)   # rose vierge (sans texte) : pour mesurer la lumière
mk=(ndimage.binary_dilation(rose|pan,iterations=6)).astype(np.uint8)*255
g=lambda x:cv2.cvtColor(x.astype(np.uint8),cv2.COLOR_RGB2GRAY)
sift=cv2.SIFT_create(4000);bf=cv2.BFMatcher();kr,dr=sift.detectAndCompute(g(N[REF-A0]),mk);gr=cv2.GaussianBlur(g(N[REF-A0]).astype(np.float32),(0,0),1.5)
def estime(i,init):
    fr=N[i];k2,d2=sift.detectAndCompute(g(fr),None);cand=[]
    if d2 is not None and len(k2)>10:
        m=[a for a,b in bf.knnMatch(dr,d2,k=2) if a.distance<0.75*b.distance]
        if len(m)>=10:
            Hd,inl=cv2.findHomography(np.float32([kr[x.queryIdx].pt for x in m]),np.float32([k2[x.trainIdx].pt for x in m]),cv2.RANSAC,3.0)
            if Hd is not None and inl.sum()>=8:cand.append(Hd)
    if init is not None:cand.append(init)
    best=None;gf=cv2.GaussianBlur(g(fr).astype(np.float32),(0,0),1.5)
    for Hx in cand:
        try:_,Hx2=cv2.findTransformECC(gr,gf,Hx.astype(np.float32),cv2.MOTION_HOMOGRAPHY,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,80,1e-5),mk,5)
        except cv2.error:Hx2=Hx.astype(np.float32)
        wr=cv2.warpPerspective(gr,Hx2,(W,H));mw=cv2.warpPerspective(mk,Hx2,(W,H))>0
        if mw.sum()<300:continue
        sc=np.corrcoef(wr[mw],gf[mw])[0,1]
        if best is None or sc>best[0]:best=(sc,Hx2.astype(np.float64))
    return best
# position du flacon : géométrie lissée (fix/geo_lissee.json : haut du rose, centre, largeur), sans tremblement ;
# l'étiquette refaite suit le flacon par agrandissement + déplacement (le flacon est posé, la caméra zoome).
G=json.load(open(os.path.join(HD,'fix','geo_lissee.json')));R=REF-A0
Hs={};TH=[]
for i in range(len(N)):
    if G['w'][i] is None or G['w'][R] is None:continue
    s=G['w'][i]/G['w'][R];cr=np.array([G['xc'][R],G['y0'][R]+0.69*G['w'][R]]);ck=np.array([G['xc'][i],G['y0'][i]+0.69*G['w'][i]])
    th=0.0
    if i+A0<9916:   # flacon dans la main : inclinaison mesurée sur le rose de l'étiquette (axe principal), peau exclue
        o=N[i].astype(int);wk=G['w'][i];ya,yb,xa,xb=int(max(0,G['y0'][i]-0.1*wk)),int(min(H,G['y0'][i]+1.5*wk)),int(max(0,G['xc'][i]-0.8*wk)),int(min(W,G['xc'][i]+0.8*wk))
        z=o[ya:yb,xa:xb];pk=(z[...,0]>105)&(z[...,1]<85)&(z[...,0]-z[...,1]>60);pk=ndimage.binary_opening(pk,iterations=2)
        rows=np.nonzero(pk.sum(1)>0.4*wk)[0]
        if len(rows)>10:
            rows=rows[len(rows)//3:]   # moitié basse : les doigts tiennent le haut
            L_=np.array([np.nonzero(pk[r])[0].min() for r in rows]);R_=np.array([np.nonzero(pk[r])[0].max() for r in rows])
            pl=np.polyfit(rows,L_,1)[0];th=-float(np.degrees(np.arctan(pl)))   # bord gauche seul : les doigts couvrent le côté droit
    TH.append((i,th));Hs[i]=(1.0,(s,cr,ck))
TH0=dict(TH);ii=sorted(TH0);ang=np.array([TH0[i] for i in ii]);
from scipy.signal import savgol_filter
main=[k for k,i in enumerate(ii) if i+A0<9916]
if len(main)>5:ang[main]=savgol_filter(np.clip(ang[main],-25,25),5,1)
for k,i in enumerate(ii):
    if 9905<=i+A0<9916:ang[k]*=(9916-(i+A0))/11.0   # flacon qui se pose : redevient droit
for k,i in enumerate(ii):
    s,cr,ck=Hs[i][1];t=np.radians(ang[k] if i+A0<9916 else 0.0);c,sn=np.cos(t),np.sin(t)
    Rm=np.array([[s*c,-s*sn],[s*sn,s*c]]);tr=ck-Rm@cr;Hs[i]=(1.0,np.array([[Rm[0,0],Rm[0,1],tr[0]],[Rm[1,0],Rm[1,1],tr[1]],[0,0,1]]))
print('inclinaisons (main) :',[round(float(ang[k]),1) for k in main][:30])
print('images avec étiquette :',len(Hs),'/',len(N))
out=[];prevc=None
for i in range(len(N)):
    x=N[i].astype(np.float32);FO.fin_offre(i+A0,x,M)
    if i in Hs and Hs[i][0]>=0.6:
        Hm=Hs[i][1];ech=float(np.sqrt(abs(np.linalg.det(Hm[:2,:2]))))
        p=pat.copy()
        if ech<0.9:p=cv2.GaussianBlur(p,(0,0),0.45/ech)   # étiquette plus petite que la référence : pas de crénelage
        pw=cv2.warpPerspective(p,Hm,(W,H),flags=cv2.INTER_LINEAR);zw=cv2.warpPerspective(zf,Hm,(W,H))
        fw=cv2.warpPerspective(fond,Hm,(W,H),flags=cv2.INTER_NEAREST)>0;rw=cv2.warpPerspective(propre,Hm,(W,H))
        if fw.sum()>50:pw=pw*float(np.clip(np.median(x[fw].mean(1))/max(np.median(rw[fw].mean(1)),1),0.6,1.6))   # lumière de l'image (une seule intensité : couleurs gardées)
        c=cv2.perspectiveTransform(np.float32([[[ (rose.nonzero()[1].mean()),(rose.nonzero()[0].mean())]]]),Hm)[0,0]
        if prevc is not None:
            dv=c-prevc;L=float(np.linalg.norm(dv))*0.5
            if L>1.5:
                n=int(min(L,14));u=dv/np.linalg.norm(dv);ker=np.zeros((2*n+1,2*n+1),np.float32)
                for q in np.linspace(-0.5,0.5,4*n+1):ker[int(round(n+q*n*u[1])),int(round(n+q*n*u[0]))]=1
                pw=cv2.filter2D(pw,-1,ker/ker.sum());zw=cv2.filter2D(zw,-1,ker/ker.sum())
        prevc=c
        o=x.astype(int);peau=(o[...,0]>o[...,1]+12)&(o[...,1]>85)&(o[...,0]-o[...,1]<90)&(o[...,1]>o[...,2]-5)&(o[...,0]>120)
        peau=ndimage.binary_opening(peau,iterations=2);zw=zw*(~ndimage.binary_dilation(peau,iterations=1))
        x=x*(1-zw[...,None])+pw*zw[...,None]
    else:prevc=None
    out.append(np.clip(x,0,255).astype(np.uint8))
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-crf','12','-preset','medium','-pix_fmt','yuv420p',os.path.join(E,'etiquette_720.mp4')],stdin=subprocess.PIPE)
for o in out:p.stdin.write(o.tobytes())
p.stdin.close();p.wait();json.dump(list(range(A0,A1+1)),open(os.path.join(E,'etiquette.json'),'w'))
idx=[12,14,16,20,25,30,36,45,60,90,150,229]
im=np.vstack([np.hstack([np.vstack([N[i][250:1000,120:620],out[i][250:1000,120:620]]) for i in idx[k:k+6]]) for k in (0,6)])
cv2.imwrite(os.path.join(E,'suivi_controle.jpg'),cv2.cvtColor(cv2.resize(im,None,fx=0.4,fy=0.4),cv2.COLOR_RGB2BGR))
