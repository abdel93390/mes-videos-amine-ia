"""Vérifie, passage par passage, que MuseTalk a bien changé la BOUCHE et pas autre chose (ex. une cheminée prise pour un visage).
Usage : ~/.cache/sr/env/bin/python verifier_levres.py travaux.json      (liste [[plan_360, voix, sortie], ...])
Pour chaque passage : nombre d'images où la zone changée est loin de la bouche (repérée par YuNet, visage le plus sûr). Il faut 0 ou presque."""
import sys,json,os,cv2,numpy as np
det=None
def images(v):
    c=cv2.VideoCapture(v)
    while True:
        r,im=c.read()
        if not r:break
        yield im
mauvais=[]
for k,(vin,_,vout,*xy) in enumerate(json.load(open(sys.argv[1]))):
    n=loin=0;ecarts=[];pos=xy[0] if xy else None  # [x, y] du lot : personne qui parle, suivie comme dans MuseTalk
    for a,b in zip(images(vin),images(vout)):
        if det is None:det=cv2.FaceDetectorYN.create(os.path.expanduser('~/.cache/musetalk/face_detection_yunet_2023mar.onnx'),'',(a.shape[1],a.shape[0]),0.5,0.3,50)
        n+=1;_,f=det.detect(a)
        if f is None or not len(f):continue
        v=max(f,key=lambda x:x[14]) if pos is None else min(f,key=lambda x:np.hypot(x[0]+x[2]/2-pos[0],x[1]+x[3]/2-pos[1]))
        if pos is not None:pos=(v[0]+v[2]/2,v[1]+v[3]/2)
        d=np.abs(a.astype(int)-b.astype(int)).max(-1)>6;ys,xs=np.nonzero(d)
        if len(ys)<20:continue
        e=np.hypot(np.median(ys)-(v[11]+v[13])/2,np.median(xs)-(v[10]+v[12])/2)/v[2];ecarts.append(e);loin+=e>0.6
    ok=loin<=max(2,n//50)
    print(f"{'ok ' if ok else 'À REFAIRE'} passage {k:02d} : {n} images, {loin} loin de la bouche, écart médian {np.median(ecarts) if ecarts else -1:.2f}")
    if not ok:mauvais.append(k)
print('à refaire :',mauvais if mauvais else 'aucun')
