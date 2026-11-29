"""Vrai décor sous les sous-titres effacés : chaque pixel effacé reprend le vrai pixel d'une image voisine du même plan,
là où il n'y avait pas de texte ET où l'image ne bouge pas autour (sinon on garde l'effaceur).
Usage : python3 vrai_decor.py <source_avec_texte.mp4> <effacee.mp4> <analyse.json (plans)> <sortie_dir> --images A-B [--bande 405,505] [--portee 90]
Écrit <sortie_dir>/bande_<i>.npy (bande corrigée, taille d'origine) et <sortie_dir>/reste_<i>.npy (pixels restés « effaceur »)."""
import sys,os,json,argparse,subprocess,numpy as np
from scipy import ndimage as nd
p=argparse.ArgumentParser();p.add_argument('src');p.add_argument('clean');p.add_argument('analyse');p.add_argument('out')
p.add_argument('--images',required=True);p.add_argument('--bande',default='405,505');p.add_argument('--portee',type=int,default=90)
p.add_argument('--boites',required=True,help='st_boites.json (outils/bandeau-blanc/detecter.py) : vrais sous-titres');p.add_argument('--seuil_texte',type=float,default=18);p.add_argument('--seuil_mouvement',type=float,default=4.0);A=p.parse_args()
a,b=map(int,A.images.split('-'));Y0,Y1=map(int,A.bande.split(','))
an=json.load(open(A.analyse));plans=sorted(an['plans'])+[10**9]
pr=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=p=0',A.src],capture_output=True,text=True).stdout.strip().split(',')
W,H=int(pr[0]),int(pr[1]);h=Y1-Y0
def plan(t):
    k=max(i for i,c in enumerate(plans) if c<=t);return plans[k],plans[k+1]
lo=max(plan(a)[0],a-A.portee);hi=min(plan(b-1)[1],b+A.portee)
def bandes(v):
    r=subprocess.run(['ffmpeg','-v','error','-i',v,'-vf',f"select='between(n\\,{lo}\\,{hi-1})',crop={W}:{h}:0:{Y0}",'-vsync','0','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return np.frombuffer(r,np.uint8).reshape(-1,h,W,3).astype(np.float32)
S=bandes(A.src);C=bandes(A.clean);n=min(len(S),len(C));S,C=S[:n],C[:n]
BX={int(k):v for k,v in json.load(open(A.boites)).items()}
def zone(t):
    z=np.zeros((h,W),bool)
    if t in BX:x0,y0,x1,y1=BX[t];z[max(0,y0-Y0-10):max(0,y1-Y0+10),max(0,x0-12):x1+12]=True
    return z
Z=np.array([zone(lo+i) for i in range(n)])
# texte = ce que l'effaceur a changé DANS un vrai sous-titre ; ailleurs l'effaceur s'est trompé : on garde l'image d'origine
M=np.array([nd.binary_dilation(np.abs(S[i]-C[i]).max(-1)>A.seuil_texte,iterations=2)&Z[i] for i in range(n)])
os.makedirs(A.out,exist_ok=True);stats=[]
def lissage(x,w,s=6):
    num=nd.gaussian_filter(x*w,s);den=nd.gaussian_filter(w,s);return num/np.maximum(den,1e-3),den
for t in range(a,b):
    i=t-lo
    if i<0 or i>=n:continue
    out=np.where(M[i][...,None],C[i],S[i]);need=M[i].copy();tot=need.sum()
    if tot:
        p0,p1=plan(t);gris=S[i].mean(-1)
        for d in sorted(range(-A.portee,A.portee+1),key=lambda d:(abs(d),d)):
            j=i+d
            if d==0 or j<0 or j>=n or not(p0<=t+d<p1):continue
            libre=need&~M[j]
            if not libre.any():continue
            w=(~M[i]&~M[j]).astype(np.float32)  # pixels vrais dans les deux images : mesure du mouvement autour
            mv,den=lissage(np.abs(gris-S[j].mean(-1)),w)
            ok=libre&(mv<A.seuil_mouvement)&(den>0.25)
            out[ok]=S[j][ok];need&=~ok
            if not need.any():break
    np.save(f'{A.out}/bande_{t}.npy',out.astype(np.uint8));np.save(f'{A.out}/reste_{t}.npy',need)
    stats.append((t,int(tot),int(need.sum())))
T=sum(s[1] for s in stats);R=sum(s[2] for s in stats)
print(f"images {a}-{b} : {T} pixels effacés, {T-R} repris du vrai décor ({100*(T-R)/max(1,T):.0f} %), {R} gardés de l'effaceur")
