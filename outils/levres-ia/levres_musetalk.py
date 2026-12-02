"""Lèvres MuseTalk 1.5 (licence MIT) sur la machine, sans carte graphique, sans mmpose ni analyse du visage :
visage repéré par YuNet (OpenCV, MIT), bas du visage recollé avec un bord adouci.
Usage : python levres_musetalk.py <video.mp4> <voix.wav> <sortie.mp4> [--fps 30] [--bf16]
        python levres_musetalk.py --lot travaux.json [--bf16]     (liste [[video, voix, sortie], ...] : modèle chargé une seule fois)
        Plusieurs visages dans le plan : 4e élément [x, y] (pixels de la vidéo) = où est la personne qui parle, ex. [[v, voix, s, [370, 430]]].
        Le visage choisi est ensuite suivi d'une image à l'autre (le plus proche du précédent), jamais remplacé par un autre.
--bf16 : calcul en bfloat16, 2 fois plus rapide (écart d'image 0,7 sur 255, invisible) : conseillé.
Travailler sur l'image à sa taille d'origine (ex. 360x640) puis passer le résultat dans l'IA de netteté : la bouche reste nette."""
import os,sys,argparse,contextlib,cv2,numpy as np,torch,subprocess,time,json
BASE=os.path.expanduser('~/.cache/musetalk');R=os.path.join(BASE,'repo');sys.path.insert(0,R)
from transformers import WhisperModel
from musetalk.utils.utils import load_all_model,datagen
from musetalk.utils.audio_processor import AudioProcessor
p=argparse.ArgumentParser();p.add_argument('video',nargs='?');p.add_argument('audio',nargs='?');p.add_argument('sortie',nargs='?')
p.add_argument('--fps',type=int,default=30);p.add_argument('--marge',type=int,default=10);p.add_argument('--bf16',action='store_true')
p.add_argument('--max',type=int,default=0);p.add_argument('--lot');A=p.parse_args()
travaux=json.load(open(A.lot)) if A.lot else [[A.video,A.audio,A.sortie]]
travaux=[[os.path.abspath(x) for x in t[:3]]+list(t[3:4]) for t in travaux];os.chdir(R)
torch.set_num_threads(os.cpu_count());dev=torch.device('cpu')
vae,unet,pe=load_all_model(unet_model_path='models/musetalkV15/unet.pth',vae_type='sd-vae',unet_config='models/musetalkV15/musetalk.json',device=dev)
timesteps=torch.tensor([0],device=dev)
ap=AudioProcessor(feature_extractor_path='models/whisper');wh=WhisperModel.from_pretrained('models/whisper').to(dev).eval()
ctx=(lambda:torch.autocast('cpu',dtype=torch.bfloat16)) if A.bf16 else contextlib.nullcontext
def traiter(video,audio,sortie,cible=None):
    T0=time.time();cap=cv2.VideoCapture(video);fr=[]
    while True:
        r,im=cap.read()
        if not r:break
        fr.append(im)
        if A.max and len(fr)>=A.max:break
    H,W=fr[0].shape[:2]
    det=cv2.FaceDetectorYN.create(os.path.join(BASE,'face_detection_yunet_2023mar.onnx'),'',(W,H),0.5,0.3,50);boxes=[];dets=[]
    for im in fr:
        _,f=det.detect(im);dets.append([] if f is None else list(f))
    # un seul visage suivi sur tout le passage (MB1470 HD, 02/12/2026 : la maman en haut de l'image prise à la place de la fillette
    # sur certaines images -> sa bouche bougeait sur la voix de la fillette). Départ : le visage le plus proche de `cible`,
    # sinon le plus sûr (pas le plus grand : une cheminée a été prise pour un visage) ; ensuite le plus proche du précédent.
    ctr=lambda v:(v[0]+v[2]/2,v[1]+v[3]/2);prec=None
    if cible is not None:prec=tuple(cible)
    else:
        tous=[v for d in dets for v in d]
        if tous:prec=ctr(max(tous,key=lambda v:v[14]))
    for d in dets:
        if not d or prec is None:boxes.append(None);continue
        f=min(d,key=lambda v:(ctr(v)[0]-prec[0])**2+(ctr(v)[1]-prec[1])**2)
        if ((ctr(f)[0]-prec[0])**2+(ctr(f)[1]-prec[1])**2)**0.5>max(f[2],f[3]):boxes.append(None);continue  # trop loin : pas le même visage
        prec=ctr(f);x,y,w,h=f[:4];nez_y=f[9]
        y2=y+h+A.marge;y1=nez_y-(y2-nez_y);boxes.append([x,y1,x+w,y2])
    ok=[i for i,b in enumerate(boxes) if b is not None]
    if not ok:print('aucun visage :',video,flush=True);return
    # trous et lissage dans le temps (le cadrage ne doit pas trembler)
    B=np.array([boxes[min(ok,key=lambda j:abs(j-i))] for i in range(len(fr))],float)
    # visage perdu plus de 5 images (la personne se retourne : garçon de dos, MB1470 HD) : image d'origine gardée, fondu de 4 images
    loin=[min(abs(j-i) for j in ok)>5 for i in range(len(fr))];sk=[i for i,l in enumerate(loin) if l]
    poids=[0.0 if loin[i] else (min(1.0,min(abs(i-j) for j in sk)/4) if sk else 1.0) for i in range(len(fr))]
    k=np.ones(5)/5;B=np.stack([np.convolve(np.pad(B[:,c],2,mode='edge'),k,'valid') for c in range(4)],1)
    B=[[max(0,int(round(b[0]))),max(0,int(round(b[1]))),min(W,int(round(b[2]))),min(H,int(round(b[3])))] for b in B]
    feat,lib_len=ap.get_audio_feature(audio)
    chunks=ap.get_whisper_chunk(feat,dev,unet.model.dtype,wh,lib_len,fps=A.fps,audio_padding_length_left=2,audio_padding_length_right=2)[:len(fr)]
    lat=[vae.get_latents_for_unet(cv2.resize(im[y1:y2,x1:x2],(256,256),interpolation=cv2.INTER_LANCZOS4)) for im,(x1,y1,x2,y2) in zip(fr,B)]
    res=[]
    with torch.no_grad(),ctx():
        for wb,lb in datagen(chunks,lat,8,device=dev):
            af=pe(wb.to(dev));pl=unet.model(lb.to(dev,dtype=unet.model.dtype),timesteps,encoder_hidden_states=af).sample
            res+=list(vae.decode_latents(pl.float()))
    n=min(len(res),len(fr));out=[]
    for i in range(n):
        x1,y1,x2,y2=B[i];w,h=x2-x1,y2-y1;f=cv2.resize(res[i],(w,h),interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
        m=np.zeros((h,w),np.float32);cv2.ellipse(m,(w//2,int(h*0.74)),(int(w*0.40),int(h*0.24)),0,0,360,1,-1)
        m=cv2.GaussianBlur(m,(0,0),max(2,w/25))[...,None]*poids[i]
        im=fr[i].astype(np.float32);im[y1:y2,x1:x2]=im[y1:y2,x1:x2]*(1-m)+f*m;out.append(np.clip(im,0,255).astype(np.uint8))
    out+=fr[n:]
    w=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(A.fps),'-i','-','-c:v','libx264','-qp','0','-preset','ultrafast','-pix_fmt','yuv444p',sortie],stdin=subprocess.PIPE)
    for im in out:w.stdin.write(im.tobytes())
    w.stdin.close();w.wait();print('écrit',sortie,len(out),'images ;',sum(1 for i in range(n) if poids[i]>0),'avec lèvres ;',round(time.time()-T0),'s',flush=True)
for t in travaux:traiter(*t)
