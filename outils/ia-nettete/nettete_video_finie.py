"""Netteté IA (Real-ESRGAN) sur les images A..B d'une vidéo FINIE (sous-titres déjà incrustés), en gardant les sous-titres d'origine nets (masque exact de fiche.rendu.textes).
ETAPE=masques (env outils) puis ETAPE=ia (env effaceur). Usage : nettir.py video fiche A B sortie.mkv"""
import sys, os, json, subprocess, numpy as np, cv2, time
E=os.environ.get('ETAPE','masques'); V,F,A,B,S=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
W,H=1080,1920
if E=='masques':
    sys.path.insert(0,'/home/user/amine-monteur-video-ia/amine/scripts'); from rendu import texte_ombre
    T=json.load(open(F))['rendu']['textes']; c={}
    def cal(t):
        k=id(t)
        if k not in c: c[k]=texte_ombre(W,H,t['lignes'],t['y'],t.get('taille',46),t.get('graisse',700),tuple(t.get('couleur',[255,255,255])),tuple(t.get('couleur_ombre',[0,0,0])),tuple(t.get('decalage',[1,2])),t.get('flou',2.0),t.get('trait',3),t.get('x'),t.get('interligne',1.08),t.get('largeur',590),t.get('police'))
        return c[k]
    M=[]
    for o in range(A,B+1):
        m=np.zeros((H,W),np.float32)
        for t in T:
            if t['images'][0]<=o<=t['images'][1]:
                k=cal(t)
                if k.arr is not None: m[k.y0:k.y1,k.x0:k.x1]=np.maximum(m[k.y0:k.y1,k.x0:k.x1],k.arr[...,3]/255.)
        m=cv2.dilate(m,np.ones((7,7),np.uint8)); m=cv2.GaussianBlur(m,(0,0),2.5)
        M.append((np.clip(m*1.6,0,1)*255).astype(np.uint8))
    np.save('masques.npy',np.array(M)); print('masques',len(M)); sys.exit()
sys.path.insert(0,'/home/user/mes-videos-amine-ia/outils/ia-nettete'); from sr import charge, agrandit
m=charge('general'); M=np.load('masques.npy')
r=subprocess.Popen(['ffmpeg','-v','error','-i',V,'-vf',f"select='between(n\\,{A}\\,{B})'",'-vsync','0','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
w=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','ffv1','-pix_fmt','bgr0',S],stdin=subprocess.PIPE)
t0=time.time(); ex=[]
for i in range(B-A+1):
    x=np.frombuffer(r.stdout.read(W*H*3),np.uint8).reshape(H,W,3)
    y=agrandit(m,cv2.resize(x,(360,640),interpolation=cv2.INTER_AREA),(W,H))
    a=(M[i].astype(np.float32)/255)[...,None]
    z=(x*a+y*(1-a)).round().astype(np.uint8)
    w.stdin.write(z.tobytes())
    if A+i in (2365,2410,2420,2440,2500,2530): ex.append((A+i,x.copy(),z))
    if i%20==0: print(A+i,f'{time.time()-t0:.0f}s',flush=True)
w.stdin.close(); w.wait(); np.save('exemples.npy',np.array([np.stack([a,b]) for _,a,b in ex])); print('fini',f'{time.time()-t0:.0f}s')
