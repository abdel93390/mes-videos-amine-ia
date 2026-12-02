"""Même rose que la scène : la nouvelle étiquette (segment refait) prend la teinte, la clarté et la saturation du rose
de l'étiquette d'origine, image par image (le blanc des lettres reste blanc).
Usage : python3 teinte_etiquette.py <base.mp4> <refait.mp4> <sortie.mp4> [--force 1.0] [--apercu k1,k2 dossier]
base et refait : mêmes images, même nombre (refait = segment --segment de etiquette_en_main / reetiqueter_pot, même début).
Pourquoi : MB1470 HD (02/12/2026), le rose Betalia ressortait plus vif et plus foncé que le rose doux du pot d'origine : « collé »."""
import argparse,subprocess,numpy as np,cv2
p=argparse.ArgumentParser();p.add_argument('base');p.add_argument('refait');p.add_argument('sortie');p.add_argument('--force',type=float,default=1.0)
p.add_argument('--apercu',nargs=2);A=p.parse_args()
def taille(v):
    o=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=p=0',v],capture_output=True,text=True).stdout.strip().split(',');return int(o[0]),int(o[1])
W,H=taille(A.refait)
def flux(v):
    q=subprocess.Popen(['ffmpeg','-v','error','-i',v,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    while len(x:=q.stdout.read(W*H*3))==W*H*3:yield np.frombuffer(x,np.uint8).reshape(H,W,3)
def rose(f):
    f=f.astype(np.int16);r,g,b=f[...,0],f[...,1],f[...,2];return (r>70)&(g<0.6*r)&(r-g>40)
st=[]  # par image : (moyenne Lab du rose d'origine, du nouveau rose, saturations) ou None ; lecture en flux (plans longs : pas tout en mémoire)
for i,(Bi,Ri) in enumerate(zip(flux(A.base),flux(A.refait))):
    B={i:Bi};Rf={i:Ri}
    d=np.abs(Rf[i].astype(np.int16)-B[i].astype(np.int16)).max(2)>10
    if d.sum()<300:st.append(None);continue
    zone=cv2.erode(cv2.dilate(d.astype(np.uint8),np.ones((9,9),np.uint8)),np.ones((15,15),np.uint8))>0  # intérieur de la zone changée
    lo,ln=cv2.cvtColor(B[i],cv2.COLOR_RGB2LAB).astype(np.float32),cv2.cvtColor(Rf[i],cv2.COLOR_RGB2LAB).astype(np.float32)
    po,pn=rose(B[i])&zone,rose(Rf[i])&zone
    if po.sum()<150 or pn.sum()<150:st.append(None);continue
    st.append((lo[po].mean(0),ln[pn].mean(0),np.sqrt(((lo[po][:,1:]-128)**2).sum(1)).mean(),np.sqrt(((ln[pn][:,1:]-128)**2).sum(1)).mean()))
n=len(st);ok=[i for i,s in enumerate(st) if s is not None]
def lisse(j,c=None):
    v=np.array([st[i][j] if c is None else st[i][j][c] for i in ok],float);x=np.array(ok,float);o=[]
    for i in range(n):
        w=np.exp(-((x-i)/6.0)**2);o.append((w*v).sum()/max(w.sum(),1e-6) if len(ok) else 0)
    return np.array(o)
if not ok:raise SystemExit('aucun rose trouvé')
MO=np.stack([lisse(0,c) for c in range(3)],1);MN=np.stack([lisse(1,c) for c in range(3)],1);SO=lisse(2);SN=lisse(3)
w_=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-qp','0','-preset','ultrafast','-pix_fmt','yuv444p',A.sortie],stdin=subprocess.PIPE)
ap=set(map(int,A.apercu[0].split(','))) if A.apercu else set()
nb=0
for i,(Bi,f) in enumerate(zip(flux(A.base),flux(A.refait))):
    B={i:Bi};nb+=1
    if i<n:
        d=np.abs(f.astype(np.int16)-B[i].astype(np.int16)).max(2)>10
        if d.sum()>=300:
            m=cv2.GaussianBlur(cv2.dilate(d.astype(np.uint8),np.ones((5,5),np.uint8)).astype(np.float32),(0,0),2)[...,None]
            l=cv2.cvtColor(f,cv2.COLOR_RGB2LAB).astype(np.float32)
            sat=np.sqrt((l[...,1]-128)**2+(l[...,2]-128)**2);wr=np.clip(sat/max(SN[i],1),0,1)[...,None]  # part de rose du pixel
            k=SO[i]/max(SN[i],1)  # saturation : même force que le rose d'origine
            t=l.copy();t[...,1:]=128+(l[...,1:]-128)*k;t+= (MO[i]-np.array([MN[i][0],128+(MN[i][1]-128)*k,128+(MN[i][2]-128)*k]))
            t=l+(t-l)*wr*A.force
            g=cv2.cvtColor(np.clip(t,0,255).astype(np.uint8),cv2.COLOR_LAB2RGB).astype(np.float32)
            f=np.clip(f*(1-m)+g*m+0.5,0,255).astype(np.uint8)
            if i in ap:cv2.imwrite(f'{A.apercu[1]}/teinte_{i}.png',cv2.cvtColor(np.concatenate([B[i],f],1),cv2.COLOR_RGB2BGR))
    w_.stdin.write(np.ascontiguousarray(f).tobytes())
w_.stdin.close();w_.wait();print('écrit',A.sortie,nb,'images ; rose suivi sur',len(ok))
