import sys,json,shutil,os,subprocess,numpy as np,cv2
sys.path.insert(0,'/tmp/claude-0/s/207627840059/scratchpad/main/outils/effacer-objets')
from effacer_objets import Lama
from PIL import Image,ImageDraw,ImageFont
lama=Lama('/root/.cache/effaceur/big-lama.pt')
def lm(bgr,m):
    return cv2.cvtColor(np.asarray(lama(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB),m)),cv2.COLOR_RGB2BGR)
# carte de fin 06
c=cv2.VideoCapture('06/vm.mp4'); c.set(1,570); _,f=c.read()
m=np.zeros(f.shape[:2],np.uint8); cv2.circle(m,(578,268),118,1,-1)
f=lm(f,m>0)
im=Image.fromarray(cv2.cvtColor(f,cv2.COLOR_BGR2RGB)); d=ImageDraw.Draw(im)
P='/home/user/mes-videos-amine-ia/outils/polices/Poppins-Bold.ttf'
F=ImageFont.truetype(P,58); G=ImageFont.truetype(P,42)
for i,t in enumerate(["Le cadeau qu'on porte","tout l'hiver."]): d.text((360,780+i*80),t,font=F,fill=(90,15,35),anchor='mm')
d.rounded_rectangle([120,945,600,1025],radius=40,fill=(105,20,42)); d.text((360,985),"LIVRAISON OFFERTE",font=G,fill=(255,240,215),anchor='mm')
d.rounded_rectangle([170,1080,550,1160],radius=40,fill=(255,255,255),outline=(105,20,42),width=4); d.text((360,1120),"J'EN PROFITE",font=G,fill=(105,20,42),anchor='mm')
im.save('06/carte_fr.png'); carte=cv2.cvtColor(np.asarray(im),cv2.COLOR_RGB2BGR)

cuts={'03':(382,399),'06':(96,179),'09':(200,223),'15':(318,337)}
for k in sys.argv[1:]:
    v=cv2.VideoCapture(k+'/vm.mp4'); h=cv2.VideoCapture('11/hd/src.mp4') if k=='11' else None
    W,H=720,1280
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-qp','0','-preset','ultrafast','-pix_fmt','yuv420p',k+'/base.mp4'],stdin=subprocess.PIPE)
    a,b=cuts.get(k,(0,0)); i=0; n=0; cov=[]
    while True:
        ok,f=v.read()
        if not ok: break
        if h is not None:
            _,g=h.read(); sm=cv2.resize(g,(576,1024),interpolation=cv2.INTER_AREA)
            df=cv2.GaussianBlur(np.abs(sm.astype(np.float32)-f).max(2),(0,0),2.5)
            m=cv2.dilate((df>38).astype(np.uint8),np.ones((9,9),np.uint8))
            m=cv2.GaussianBlur(cv2.resize(m,(W,H)).astype(np.float32),(0,0),3)[...,None]
            cov.append(float(m.mean()))
            f=(g*(1-m)+cv2.resize(f,(W,H),interpolation=cv2.INTER_LANCZOS4)*m).astype(np.uint8)
        if k=='15' and 621<=i<718:
            mm=np.zeros(f.shape[:2],bool); mm[345:422,325:500]=True; f=lm(f,mm)
        if f.shape[:2]!=(H,W): f=cv2.resize(f,(W,H),interpolation=cv2.INTER_LANCZOS4)
        if not(a<=i<b) and not(k=='06' and i>=529): p.stdin.write(f.tobytes()); n+=1
        i+=1
    if k=='06':
        while n<549: p.stdin.write(carte.tobytes()); n+=1
    p.stdin.close(); p.wait()
    fj=k+'/voix/lignes.json'; src=k+'/voix/lignes_source.json'
    if not os.path.exists(src): shutil.copy(fj,src)
    L=json.load(open(src))
    if b:
        for l in L:
            t=l['debut']; l['debut']=round(t-(b-a)/30 if t>=b/30 else min(t,a/30),2)
    if k=='06':
        L=[l for l in L if l['id']!='S2b']
        for l in L:
            if l['id']=='S2': l['debut']=2.55
    json.dump(L,open(fj,'w'),ensure_ascii=False,indent=1)
    print(k,n/30,np.mean(cov) if cov else '',flush=True)
