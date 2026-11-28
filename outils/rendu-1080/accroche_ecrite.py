"""Accroche écrite en grand pendant les premières secondes (pour ceux qui regardent sans le son).
Usage : python3 accroche_ecrite.py <entree.mp4> <sortie.mp4> --titre "MON FILS DE 11 ANS A APPELÉ L'AMBULANCE POUR MOI" [--duree 3] [--y 0.2] [--couleur 216,27,96]
Cadre sombre opaque arrondi avec barre de couleur (même style que couverture.py), dans le haut de l'image (y = centre en fraction de la hauteur,
loin du bandeau des sous-titres), puis fondu de 0,4 s. Son copié, vidéo recompressée une fois (crf 20)."""
import sys,os,argparse,subprocess,json,tempfile
from PIL import Image,ImageDraw,ImageFont
p=argparse.ArgumentParser();p.add_argument('entree');p.add_argument('sortie');p.add_argument('--titre',required=True);p.add_argument('--duree',type=float,default=3.0)
p.add_argument('--y',type=float,default=0.2);p.add_argument('--couleur',default='216,27,96');A=p.parse_args()
FONT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','polices','Poppins-Bold.ttf');C=tuple(int(x) for x in A.couleur.split(','))
pr=json.loads(subprocess.run(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=width,height','-of','json',A.entree],capture_output=True,text=True).stdout)['streams'][0];W,H=pr['width'],pr['height'];k=W/1080
def couper(t,f,lmax):
    ws=t.split();L=[];cur=''
    for w in ws:
        x=(cur+' '+w).strip()
        if f.getlength(x)<=lmax:cur=x
        else:L.append(cur);cur=w
    return L+[cur]
ta=int(80*k)
while True:
    f=ImageFont.truetype(FONT,ta);L=couper(A.titre,f,W*0.82)
    if len(L)<=4 or ta<40*k:break
    ta-=4
lh=int(ta*1.12);bh=len(L)*lh+int(60*k);yc=int(H*A.y);y0=yc-bh//2;y1=y0+bh
im=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(im)
d.rounded_rectangle([int(W*0.04),y0,int(W*0.96),y1],radius=int(34*k),fill=(15,15,20,255));d.rounded_rectangle([int(W*0.04),y0,int(W*0.04)+int(14*k),y1],radius=int(7*k),fill=C+(255,))
y=y0+int(30*k)+lh//2
for l in L:d.text((W//2,y),l,font=f,fill=(255,255,255),anchor='mm');y+=lh
png=os.path.join(tempfile.mkdtemp(),'titre.png');im.save(png)
fo=max(0,A.duree-0.4)
subprocess.run(['ffmpeg','-v','error','-y','-i',A.entree,'-loop','1','-t',str(A.duree),'-i',png,'-filter_complex',f"[1:v]format=rgba,fade=t=out:st={fo}:d=0.4:alpha=1[t];[0:v][t]overlay=0:0:eof_action=pass[v]",
                '-map','[v]','-map','0:a?','-c:v','libx264','-crf','20','-preset','medium','-pix_fmt','yuv420p','-c:a','copy','-movflags','+faststart',A.sortie],check=True)
print('écrit :',A.sortie)
