"""Lèvres MuseTalk 1.5 (licence MIT) sur la machine, sans carte graphique, sans mmpose ni analyse du visage :
visage repéré par YuNet (OpenCV, MIT), bas du visage recollé avec un bord adouci.
Usage : python levres_musetalk.py <video.mp4> <voix.wav> <sortie.mp4> [--fps 30]
Travailler sur l'image à sa taille d'origine (ex. 360x640) puis passer le résultat dans l'IA de netteté : la bouche reste nette."""
import os,sys,argparse,cv2,numpy as np,torch,subprocess
BASE=os.path.expanduser('~/.cache/musetalk');R=os.path.join(BASE,'repo');sys.path.insert(0,R)
from transformers import WhisperModel
from musetalk.utils.utils import load_all_model,datagen
from musetalk.utils.audio_processor import AudioProcessor
p=argparse.ArgumentParser();p.add_argument('video');p.add_argument('audio');p.add_argument('sortie');p.add_argument('--fps',type=int,default=30)
p.add_argument('--marge',type=int,default=10);A=p.parse_args()
A.video,A.audio,A.sortie=[os.path.abspath(x) for x in (A.video,A.audio,A.sortie)];os.chdir(R)
torch.set_num_threads(os.cpu_count());dev=torch.device('cpu')
cap=cv2.VideoCapture(A.video);fr=[]
while True:
    r,im=cap.read()
    if not r:break
    fr.append(im)
H,W=fr[0].shape[:2]
det=cv2.FaceDetectorYN.create(os.path.join(BASE,'face_detection_yunet_2023mar.onnx'),'',(W,H),0.5,0.3,50)
boxes=[]
for im in fr:
    _,f=det.detect(im)
    if f is None or not len(f):boxes.append(None);continue
    f=max(f,key=lambda v:v[2]*v[3]);x,y,w,h=f[:4];nez_y=f[9]
    y2=y+h+A.marge;y1=nez_y-(y2-nez_y);boxes.append([x,y1,x+w,y2])
# trous et lissage dans le temps (le cadrage ne doit pas trembler)
ok=[i for i,b in enumerate(boxes) if b is not None]
B=np.array([boxes[min(ok,key=lambda j:abs(j-i))] for i in range(len(fr))],float)
k=np.ones(5)/5;B=np.stack([np.convolve(np.pad(B[:,c],2,mode='edge'),k,'valid') for c in range(4)],1)
B=[[int(round(v)) for v in b] for b in B]
B=[[max(0,b[0]),max(0,b[1]),min(W,b[2]),min(H,b[3])] for b in B]
vae,unet,pe=load_all_model(unet_model_path='models/musetalkV15/unet.pth',vae_type='sd-vae',unet_config='models/musetalkV15/musetalk.json',device=dev)
timesteps=torch.tensor([0],device=dev)
ap=AudioProcessor(feature_extractor_path='models/whisper');wh=WhisperModel.from_pretrained('models/whisper').to(dev).eval()
feat,lib_len=ap.get_audio_feature(A.audio)
chunks=ap.get_whisper_chunk(feat,dev,unet.model.dtype,wh,lib_len,fps=A.fps,audio_padding_length_left=2,audio_padding_length_right=2)
lat=[]
for im,(x1,y1,x2,y2) in zip(fr,B):
    c=cv2.resize(im[y1:y2,x1:x2],(256,256),interpolation=cv2.INTER_LANCZOS4);lat.append(vae.get_latents_for_unet(c))
res=[]
with torch.no_grad():
    for wb,lb in datagen(chunks,lat,8,device=dev):
        af=pe(wb.to(dev));pl=unet.model(lb.to(dev,dtype=unet.model.dtype),timesteps,encoder_hidden_states=af).sample
        res+=list(vae.decode_latents(pl))
        print(len(res),'/',len(chunks),flush=True)
n=min(len(res),len(fr));out=[]
for i in range(n):
    x1,y1,x2,y2=B[i];w,h=x2-x1,y2-y1;f=cv2.resize(res[i],(w,h),interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    m=np.zeros((h,w),np.float32);cv2.ellipse(m,(w//2,int(h*0.74)),(int(w*0.40),int(h*0.24)),0,0,360,1,-1)
    m=cv2.GaussianBlur(m,(0,0),max(2,w/25))[...,None]
    im=fr[i].astype(np.float32);im[y1:y2,x1:x2]=im[y1:y2,x1:x2]*(1-m)+f*m;out.append(np.clip(im,0,255).astype(np.uint8))
out+=fr[n:]
w=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(A.fps),'-i','-','-c:v','libx264','-crf','10','-pix_fmt','yuv444p',A.sortie],stdin=subprocess.PIPE)
for im in out:w.stdin.write(im.tobytes())
w.stdin.close();w.wait();print('écrit',A.sortie,len(out),'images ;',n,'avec lèvres')
