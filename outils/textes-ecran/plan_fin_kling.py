# Plan de fin animé par Kling (ta photo, 8 s, presque immobile) : passé à 30 i/s, haut assombri en dégradé (sous les pastilles),
# pastilles de l'offre comme photo_fin.py. Écrit etiq/photo_fin.mp4 (même nom : déjà branché dans fin_v3.sh).
import os,sys,json,subprocess,numpy as np
from PIL import Image,ImageFont
E=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,E);import fin_offre as FO
W,H=1080,1920;A,B=9871,10109;IN=FO.IN
pas=Image.new('RGBA',(W,H),(0,0,0,0))
pas.alpha_composite(FO.pastille(W,H,W/2,252,'2 ACHETÉS + 1 OFFERT',ImageFont.truetype(IN+'Inter-Black.otf',87),(255,255,255),(214,26,92),132,contour=(4,(255,255,255)),serre=0.86,marge=50,largeur_max=W-36))
pas.alpha_composite(FO.pastille(W,H,W/2,372,'GARANTIE 90 JOURS',ImageFont.truetype(IN+'Inter-ExtraBold.otf',62),(15,15,15),(255,255,255),96,serre=0.95,marge=50))
pas.alpha_composite(FO.pastille(W,H,W/2,1748,'Lien ci-dessous',ImageFont.truetype(IN+'Inter-ExtraBold.otf',69),(15,15,15),(255,214,0),111,serre=0.95,marge=50))
pas.alpha_composite(FO.fleche(W,H,W/2,1858,96,(214,26,92)))
pa=np.asarray(pas).astype(np.float32);pal=pa[...,3:4]/255
y=np.arange(H,dtype=np.float32);deg=np.clip(1-y/300,0,1)**1.5*0.6   # dégradé sombre en haut (cache le bord refait de l'image)
rd=subprocess.Popen(['ffmpeg','-v','error','-i',os.path.join(E,'fin_kling30.mp4'),'-vf',f'scale={W}:{H}','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-crf','10','-preset','medium','-pix_fmt','yuv420p',os.path.join(E,'photo_fin.mp4')],stdin=subprocess.PIPE)
n=0;der=None
while n<B-A+1:
    b=rd.stdout.read(W*H*3)
    if len(b)<W*H*3:b=der   # si le clip est un peu court : dernière image tenue
    der=b;x=np.frombuffer(b,np.uint8).reshape(H,W,3).astype(np.float32)
    x=x*(1-deg[:,None,None]);x=x*(1-pal)+pa[...,:3]*pal;wr.stdin.write(np.clip(x,0,255).astype(np.uint8).tobytes());n+=1
    if n==120:Image.fromarray(np.clip(x,0,255).astype(np.uint8)).save(os.path.join(E,'kling_fin_milieu.jpg'),quality=92)
wr.stdin.close();wr.wait();rd.kill();json.dump(list(range(A,B+1)),open(os.path.join(E,'photo_fin.json'),'w'));print('écrit',n,'images')
