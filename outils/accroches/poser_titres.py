"""Pose un calque (accroche ou bandeau) sur les images a..b d'une vidéo finie -> clip ffv1 sans perte à remettre avec remplacer_plans.py.
Usage : poser_titres.py video.mp4 a b sortie.mkv accroche "ligne1|ligne2" [--sans-perte clip.mkv:debut]
        poser_titres.py video.mp4 a b sortie.mkv bandeau "texte"
Mot entre *étoiles* = rose de la marque. Accroche : visible dès la 1re image, fondu de 5 images à la fin. Bandeau : « pop » d'entrée, fondu de sortie."""
import sys, subprocess, numpy as np
sys.path.insert(0, __file__.rsplit('/',1)[0])
from titres import accroche, bandeau, animer
from PIL import Image
av=sys.argv[1:]; sp=None
if '--sans-perte' in av: i=av.index('--sans-perte'); c,d0=av[i+1].rsplit(':',1); sp=(c,int(d0)); del av[i:i+2]
V,a,b,out,genre,txt=av[0],int(av[1]),int(av[2]),av[3],av[4],av[5]
n=b-a+1; W,H=1080,1920
def lire(v,a,b):
    r=subprocess.run(['ffmpeg','-v','error','-i',v,'-vf',f"select='between(n\\,{a}\\,{b})'",'-vsync','0','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return np.frombuffer(r,np.uint8).reshape(-1,H,W,3)
X=lire(V,a,b).copy(); assert len(X)==n,(len(X),n)
if sp:  # images d'origine sans perte (clip déjà fini) là où elles existent
    c,d0=sp; C=lire(c,0,10**6)
    for k in range(n):
        j=a+k-d0
        if 0<=j<len(C): X[k]=C[j]
cal=accroche(txt.split('|')) if genre=='accroche' else bandeau(txt)
wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','ffv1','-pix_fmt','bgr0',out],stdin=subprocess.PIPE)
for k in range(n):
    c=animer(cal,k,n_entree=6,n_sortie=5 if genre=='accroche' else 6,n_total=n,entree=(genre!='accroche'))
    im=Image.alpha_composite(Image.fromarray(X[k]).convert('RGBA'),c).convert('RGB')
    wr.stdin.write(np.asarray(im).tobytes())
wr.stdin.close(); wr.wait(); print('écrit',out,n,'images', genre, txt)
