"""Vérification avant envoi (règle de l'élève) : la version traduite contre l'original, seconde par seconde et plan par plan.
Usage : python3 verifier.py <original.mp4> <traduit.mp4> <dossier_sortie> [--decalage 118] [--analyse analyse.json] [--exclure 0.62-0.80,0-0.08] [--fin N]
  --decalage N : l'image 0 de la version traduite = l'image N de l'original (début coupé).
  --analyse : analyse.json de la méthode (liste « plans ») pour une image au milieu de chaque plan ; sans lui, une image toutes les 3 s.
  --exclure : bandes (fractions de la hauteur) hors mesure de netteté : sous-titres, accroche…
Sorties : secondes.txt (netteté traduit / original par seconde, écart d'image, alertes) et planche_XX.jpg (« original | traduit », 48 paires par planche).
La version traduite est ramenée à la taille de l'original pour la mesure (variance du laplacien) : 1,0 = autant de détails, < 0,9 = à regarder.
Un gros écart d'image est normal sur les plans remplacés ou les textes traduits ; ailleurs, c'est un défaut à regarder."""
import argparse,json,os,subprocess
import numpy as np,cv2
P=argparse.ArgumentParser();P.add_argument('original');P.add_argument('traduit');P.add_argument('sortie')
P.add_argument('--decalage',type=int,default=0);P.add_argument('--analyse');P.add_argument('--exclure',default='');P.add_argument('--fin',type=int,default=0)
A=P.parse_args();os.makedirs(A.sortie,exist_ok=True)
def info(p):
    w,h,r,n=subprocess.run(['ffprobe','-v','error','-count_packets','-select_streams','v','-show_entries','stream=width,height,r_frame_rate,nb_read_packets','-of','csv=p=0',p],capture_output=True,text=True).stdout.strip().split(',')
    a,b=map(int,r.split('/'));return int(w),int(h),a/b,int(n)
W,H,fps,NO=info(A.original);_,_,_,NT=info(A.traduit);F=int(round(fps));D=A.decalage
fin=min(NT,NO-D,A.fin or NT)
garde=np.ones(H,bool)
for b in [x for x in A.exclure.split(',') if x]:
    a,c=map(float,b.split('-'));garde[int(a*H):int(c*H)]=False
if A.analyse:
    an=json.load(open(A.analyse));cut=sorted(set([0]+an['plans']+[an['images']]))
    mil=sorted({(a+b)//2 for a,b in zip(cut[:-1],cut[1:]) if D<=(a+b)//2<D+fin})
else:mil=list(range(D+F,D+fin,3*F))
mil=set(mil)
lit=lambda p,vf:subprocess.Popen(['ffmpeg','-v','error','-i',p,'-vf',vf,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
ro=lit(A.original,'null');rt=lit(A.traduit,f'scale={W}:{H}:flags=area');fs=W*H*3
for _ in range(D):ro.stdout.read(fs)
net=lambda g:float(cv2.Laplacian(g,cv2.CV_32F)[garde].var())
lignes=[];vign=[];TW=160;TH=int(round(TW*H/W))
for t in range(fin):
    a=ro.stdout.read(fs);b=rt.stdout.read(fs)
    if len(a)<fs or len(b)<fs:break
    o=t+D
    if o%F==F//2 or o in mil:
        A_=np.frombuffer(a,np.uint8).reshape(H,W,3);B_=np.frombuffer(b,np.uint8).reshape(H,W,3)
        if o%F==F//2:
            ga,gb=cv2.cvtColor(A_,cv2.COLOR_RGB2GRAY),cv2.cvtColor(B_,cv2.COLOR_RGB2GRAY)
            na,nb=net(ga),net(gb);ec=float(np.abs(ga[garde].astype(np.float32)-gb[garde]).mean())
            lignes.append((t/fps,nb/max(na,1e-6),ec))
        if o in mil:
            va=cv2.resize(A_,(TW,TH),interpolation=cv2.INTER_AREA);vb=cv2.resize(B_,(TW,TH),interpolation=cv2.INTER_AREA)
            vign.append((t/fps,np.hstack([va,np.full((TH,4,3),255,np.uint8),vb])))
ro.kill();rt.kill()
r=np.array([x[1] for x in lignes]);e=np.array([x[2] for x in lignes])
mm=lambda s:f'{int(s//60)}:{s%60:04.1f}'
with open(os.path.join(A.sortie,'secondes.txt'),'w') as fo:
    fo.write(f"netteté traduit/original : médiane {np.median(r):.2f}, min {r.min():.2f} ; secondes sous 0,9 : {int((r<0.9).sum())} / {len(r)}\n")
    seuil=float(np.median(e)+3*np.median(np.abs(e-np.median(e))))
    fo.write(f"écart d'image : médiane {np.median(e):.1f} ; alertes au-dessus de {seuil:.1f} (plans remplacés, textes traduits, ou défaut)\n")
    for s,x,y in lignes:fo.write(f"{mm(s)}  netteté {x:.2f}  écart {y:5.1f}{'  <- netteté' if x<0.9 else ''}{'  <- écart' if y>seuil else ''}\n")
CO,RO=6,8
for k in range(0,len(vign),CO*RO):
    n=len(vign[k:k+CO*RO]);pl=np.full((-(-n//CO)*(TH+22),CO*(2*TW+4+12),3),30,np.uint8)
    for i,(s,v) in enumerate(vign[k:k+CO*RO]):
        y=(i//CO)*(TH+22);x=(i%CO)*(2*TW+16);pl[y+20:y+20+TH,x:x+2*TW+4]=v
        cv2.putText(pl,mm(s),(x+4,y+15),cv2.FONT_HERSHEY_SIMPLEX,0.5,(255,255,255),1,cv2.LINE_AA)
    cv2.imwrite(os.path.join(A.sortie,f'planche_{k//(CO*RO)+1:02d}.jpg'),cv2.cvtColor(pl,cv2.COLOR_RGB2BGR),[cv2.IMWRITE_JPEG_QUALITY,88])
print(open(os.path.join(A.sortie,'secondes.txt')).read().split('\n',2)[:2],len(vign),'paires de plans')
