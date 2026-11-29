"""v08 : corrige la base 1080 sous les sous-titres effacés (vrai décor + image d'origine hors des vrais sous-titres + grain).
Étape 'prep'  : images 360 corrigées (seulement celles qui changent) -> corr_360_sel.mp4, liste_sel.json, masques_sel.npz
Étape 'coller': colle corr_1080_sel.mp4 (IA + couleurs) dans src.mp4 -> src_v08.mp4, avec du grain là où l'effaceur reste."""
import sys,os,json,subprocess,numpy as np
LIM=int(os.environ.get('LIMITE','0'))
from scipy import ndimage as nd
T='/home/user/amine-monteur-video-ia/travail'
D=T+'/MB1470_IA';VD=D+'/vrai_decor'
PHOTOS=[(4973,5038),(5298,5436),(6829,7347)];FLACON=(7348,7585)
BX={int(k):v for k,v in json.load(open(T+'/MB1470/st_boites.json')).items()}
def flux(v,W,H):
    q=subprocess.Popen(['ffmpeg','-v','error','-i',v,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    while True:
        x=q.stdout.read(W*H*3)
        if len(x)<W*H*3:break
        yield np.frombuffer(x,np.uint8).reshape(H,W,3)
def ecrire(chemin,W,H,crf,fmt='yuv420p'):
    return subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-crf',str(crf),'-preset','veryfast','-pix_fmt',fmt,chemin],stdin=subprocess.PIPE)
etape=sys.argv[1]
if etape=='prep':
    w=ecrire(D+'/corr_360_sel.mp4',360,640,8,'yuv444p');liste=[];masques={}
    for t,(s,c) in enumerate(zip(flux(T+'/MB1470/src.mp4',360,640),flux(T+'/MB1470/clean_vmake.mp4',360,640))):
        if LIM and t>=LIM:break
        if any(a<=t<=b for a,b in PHOTOS):continue
        box=np.zeros((640,360),bool)
        if t in BX:x0,y0,x1,y1=BX[t];box[max(0,y0-10):y1+10,max(0,x0-12):x1+12]=True
        si=s.astype(np.int16);ci=c.astype(np.int16)
        fp=nd.binary_dilation(np.abs(si-ci).max(-1)>18,iterations=3)&~box
        if t<=150:fp[590:]=False  # pastille « Généré par IA » d'origine : effacée exprès, recouverte par la nôtre
        out=c.copy();out[fp]=s[fp]
        ch=np.zeros((640,360),bool)
        try:
            bd=np.load(f'{VD}/bande_{t}.npy');ch[380:530]=(np.abs(bd.astype(np.int16)-ci[380:530]).max(-1)>0)&box[380:530]
            out[380:530][ch[380:530]]=bd[ch[380:530]]
        except FileNotFoundError:pass
        m=fp|ch
        if FLACON[0]<=t<=FLACON[1]:m[:,:120]=False
        if m.any():
            liste.append(t);masques[str(t)]=np.packbits(m);w.stdin.write(out.tobytes())
    w.stdin.close();w.wait()
    json.dump(liste,open(D+'/liste_sel.json','w'));np.savez_compressed(D+'/masques_sel.npz',**masques)
    print('images corrigées :',len(liste))
elif etape=='coller':
    liste=json.load(open(D+'/liste_sel.json'));pos={t:i for i,t in enumerate(liste)};M=np.load(D+'/masques_sel.npz')
    corr=flux(D+'/corr_1080_sel.mp4',1080,1920);w=ecrire(D+'/src_v08.mp4',1080,1920,12);rng=np.random.default_rng(3);ng=0
    for t,fr in enumerate(flux(D+'/src_v07base.mp4',1080,1920)):
        if t in pos:
            c=next(corr).astype(np.float32);f=fr.astype(np.float32)
            m=np.unpackbits(M[str(t)])[:640*360].reshape(640,360).astype(bool);m=np.kron(m,np.ones((3,3),bool))
            al=nd.gaussian_filter(nd.binary_dilation(m,iterations=9).astype(np.float32),4)[...,None]
            f=f*(1-al)+c*al
            try:r=np.load(f'{VD}/reste_{t}.npy')
            except FileNotFoundError:r=None
            if r is not None and r.any():
                rr=np.zeros((640,360),bool);rr[380:530]=r
                if FLACON[0]<=t<=FLACON[1]:rr[:,:120]=False
                rr=np.kron(rr,np.ones((3,3),bool))
                if rr.any():
                    g=f.mean(-1);hp=g-nd.gaussian_filter(g,1.5)
                    an=nd.binary_dilation(rr,iterations=30)&~nd.binary_dilation(rr,iterations=6)
                    aj=np.sqrt(max(0,hp[an].std()**2-hp[rr].std()**2)) if an.any() else 0
                    if aj>0.3:
                        b=nd.gaussian_filter(rng.standard_normal((1920,1080)).astype(np.float32),0.7);b*=aj/b.std()
                        f=f+(b*nd.gaussian_filter(rr.astype(np.float32),3))[...,None];ng+=1
            fr=np.clip(f,0,255).astype(np.uint8)
        w.stdin.write(fr.tobytes())
    w.stdin.close();w.wait();print('collé ; images avec grain :',ng)
