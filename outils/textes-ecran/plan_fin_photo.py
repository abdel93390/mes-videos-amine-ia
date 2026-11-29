# Fin de la pub : après la main qui pose le flacon (jusqu'à 9965), plan produit avec la photo Betalia de l'élève (zoom lent),
# pastilles de l'offre comme l'écran de fin. Écrit en 1080x1920 directement (pas besoin d'IA) : etiq/photo_fin.mp4 + photo_fin.json.
import os,sys,json,subprocess,numpy as np
from PIL import Image,ImageFilter,ImageEnhance,ImageFont
E=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,E);import fin_offre as FO
W,H=1080,1920;A,B=9871,10109;IN=FO.IN
ph=Image.open('/home/user/amine-monteur-video-ia/travail/MYBEET/produit/betalia_jardin_chatgpt.webp').convert('RGB')
fond=ph.resize((int(ph.width*H/ph.height*1.25),int(H*1.25)),Image.LANCZOS).filter(ImageFilter.GaussianBlur(28))
fond=ImageEnhance.Brightness(fond).enhance(0.62);x=(fond.width-W)//2;y=(fond.height-H)//2;fond=fond.crop((x,y,x+W,y+H)).convert('RGBA')
s0=0.82;Y0=430
def masque(w,h):
    m=np.ones((h,w),np.float32);f=50;r=np.linspace(0,1,f);m[:f]*=r[:,None];m[-f:]*=r[::-1][:,None];m[:,:f]*=r[None,:];m[:,-f:]*=r[::-1][None,:]
    return Image.fromarray((m*255).astype(np.uint8))
cx,cy=W/2,Y0+(80+1300)/2*s0   # centre du flacon (point fixe du zoom)
pas=Image.new('RGBA',(W,H),(0,0,0,0))
pas.alpha_composite(FO.pastille(W,H,W/2,252,'2 ACHETÉS + 1 OFFERT',ImageFont.truetype(IN+'Inter-Black.otf',87),(255,255,255),(214,26,92),132,contour=(4,(255,255,255)),serre=0.86,marge=50,largeur_max=W-36))
pas.alpha_composite(FO.pastille(W,H,W/2,372,'GARANTIE 90 JOURS',ImageFont.truetype(IN+'Inter-ExtraBold.otf',62),(15,15,15),(255,255,255),96,serre=0.95,marge=50))
pas.alpha_composite(FO.pastille(W,H,W/2,1665,'Lien ci-dessous',ImageFont.truetype(IN+'Inter-ExtraBold.otf',69),(15,15,15),(255,214,0),111,serre=0.95,marge=50))
pas.alpha_composite(FO.fleche(W,H,W/2,1792,108,(214,26,92)))
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-crf','10','-preset','medium','-pix_fmt','yuv420p',os.path.join(E,'photo_fin.mp4')],stdin=subprocess.PIPE)
n=B-A+1
for i in range(n):
    z=1+0.06*(i/(n-1))   # zoom lent ; chaque image refaite depuis la photo d'origine (Lanczos) : nette du début à la fin
    sz=s0*z;pw,phh=int(round(ph.width*sz)),int(round(ph.height*sz))
    im=ph.resize((pw,phh),Image.LANCZOS).convert('RGBA');im.putalpha(masque(pw,phh))
    fr=fond.resize((int(W*z),int(H*z)),Image.BICUBIC);ox,oy=int(cx*z-cx),int(cy*z-cy);fr=fr.crop((ox,oy,ox+W,oy+H))
    px=int(round(cx-(cx-(W-ph.width*s0)/2)*z));py=int(round(cy-(cy-Y0)*z));fr.alpha_composite(im,(px,py))
    fr.alpha_composite(pas);p.stdin.write(np.asarray(fr.convert('RGB')).tobytes())
    if i==n-1:fr.convert('RGB').save(os.path.join(E,'photo_fin_derniere.jpg'),quality=95)
p.stdin.close();p.wait()
json.dump(list(range(A,B+1)),open(os.path.join(E,'photo_fin.json'),'w'));json.dump(list(range(9871,A)),open(os.path.join(E,'etiquette_debut.json'),'w'))
print('écrit',n,'images')
