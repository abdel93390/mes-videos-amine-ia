import torch,numpy as np,cv2,glob,sys
sys.path.insert(0,'/tmp/claude-0/s/207627840059/scratchpad/main/outils/effacer-objets')
from effacer_objets import Lama
from sam2.build_sam import build_sam2_video_predictor
torch.set_num_threads(4)
p=build_sam2_video_predictor('configs/sam2.1/sam2.1_hiera_t.yaml','/root/.cache/sam2/sam2.1_hiera_tiny.pt',device='cpu')
fs=sorted(glob.glob('dec/fr/*.jpg')); N=len(fs)
M=np.zeros((N,1280,720),bool)
with torch.inference_mode():
    st=p.init_state('dec/fr',offload_video_to_cpu=True)
    # la femme au point 44 (images ~500) : visage, buste, bas, cape
    pts=np.array([[345,350],[380,640],[300,1100],[420,1100],[200,620],[500,780],[150,400],[640,420],[40,760],[120,860]],np.float32)
    lab=np.array([1,1,1,1,1,1,0,0,0,0])
    p.add_new_points_or_box(st,44,1,points=pts,labels=lab)
    for rev in (False,True):
        for i,ids,lg in p.propagate_in_video(st,start_frame_idx=44,reverse=rev):
            M[i]=(lg[0,0]>0).numpy()
np.save('dec/M.npy',M)
F=np.stack([cv2.imread(f) for f in fs])
P=np.ma.masked_array(F,np.repeat(cv2.dilate(M.astype(np.uint8).reshape(N,1280,720).transpose(1,2,0),np.ones((9,9),np.uint8)).transpose(2,0,1).astype(bool)[...,None],3,3) if N<=512 else None)
plate=np.ma.median(P,axis=0); hole=plate.mask.any(2); plate=np.asarray(plate.filled(0),np.uint8)
D=np.zeros((1280,720),np.uint8)
def poly(a): cv2.fillPoly(D,[np.array(a,np.int32)],1)
poly([(15,365),(90,265),(200,235),(300,225),(420,235),(520,262),(640,275),(715,330),(720,560),(660,660),(600,640),(595,530),(590,440),(560,350),(440,345),(250,345),(140,350),(135,520),(130,600),(70,660),(20,640),(10,480)])
for a,b,c,d in [(62,330,170,522),(208,325,292,482),(428,330,524,508),(586,330,692,524)]: cv2.rectangle(D,(a,b),(c,d),1,-1)
poly([(0,605),(30,615),(105,850),(95,965),(0,975)])
poly([(720,590),(700,605),(655,790),(665,880),(720,890)])
D=cv2.dilate(D,np.ones((7,7),np.uint8))
lama=Lama('/root/.cache/effaceur/big-lama.pt')
clean=np.asarray(lama(cv2.cvtColor(plate,cv2.COLOR_BGR2RGB),(D>0)|hole))
clean=cv2.cvtColor(clean,cv2.COLOR_RGB2BGR)
cv2.imwrite('dec/plate.png',plate); cv2.imwrite('dec/clean.png',clean); np.save('dec/D.npy',D)
v=F[44].copy(); v[M[44]]=(v[M[44]]*0.5+np.array([0,255,0])*0.5).astype(np.uint8)
cv2.imwrite('dec/chk.jpg',np.hstack([v,plate,clean]))
