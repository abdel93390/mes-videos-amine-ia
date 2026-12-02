"""Image avant/après d'un plan produit : mêmes images de la base (avant) et du segment refait (après), recadrées autour du pot.
Usage : python3 avant_apres.py <base.mp4> <apres.mp4> <sortie.jpg> --images 10,30,50 --boite x0,y0,x1,y1 [--titre "Plan 1"]
<apres.mp4> a les mêmes numéros d'images que <base.mp4> (segment --segment de etiquette_en_main / reetiqueter_pot)."""
import argparse,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont
p=argparse.ArgumentParser();p.add_argument('base');p.add_argument('apres');p.add_argument('sortie')
p.add_argument('--images');p.add_argument('--boite');p.add_argument('--titre',default='');A=p.parse_args()
W,H=1080,1920;ims=[int(x) for x in A.images.split(',')];x0,y0,x1,y1=map(int,A.boite.split(','))
def lire(v,k):
    r=subprocess.run(['ffmpeg','-v','error','-i',v,'-vf',f"select='eq(n\\,{k})'",'-vsync','0','-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return np.frombuffer(r,np.uint8).reshape(H,W,3)
F=ImageFont.truetype('/home/user/mes-videos-amine-ia/outils/polices/Montserrat-SemiBold.ttf',34)
cw,ch=x1-x0,y1-y0;bar=60
out=Image.new('RGB',(cw*2+12,(ch+bar)*len(ims)+(bar if A.titre else 0)),(255,255,255));d=ImageDraw.Draw(out);y=0
if A.titre:d.text((out.width//2,bar//2),A.titre,font=F,fill=(0,0,0),anchor='mm');y=bar
for k in ims:
    a=Image.fromarray(lire(A.base,k)[y0:y1,x0:x1]);b=Image.fromarray(lire(A.apres,k)[y0:y1,x0:x1])
    d.text((cw//2,y+bar//2),'AVANT (concurrent)',font=F,fill=(160,0,0),anchor='mm');d.text((cw+12+cw//2,y+bar//2),'APRÈS (Betalia)',font=F,fill=(0,120,0),anchor='mm')
    out.paste(a,(0,y+bar));out.paste(b,(cw+12,y+bar));y+=ch+bar
out.save(A.sortie,quality=90);print('écrit',A.sortie,out.size)
