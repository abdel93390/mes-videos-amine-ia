"""Remplace plusieurs plans d'une vidéo finie en un seul passage ; seuls les morceaux entre images clés autour des plans
sont réencodés (lecture/écriture en flux, peu de mémoire), le reste est recopié tel quel, le son aussi.
Usage : remplacer_plans.py finale.mp4 sortie.mp4 plan1.mkv:debut1 plan2.mkv:debut2 ... [--crf 16]"""
import sys,os,json,subprocess,tempfile,numpy as np
av=sys.argv[1:]; crf='16'
if '--crf' in av: i=av.index('--crf'); crf=av[i+1]; del av[i:i+2]
fin,sortie=av[0],av[1]; P=[(p.rsplit(':',1)[0],int(p.rsplit(':',1)[1])) for p in av[2:]]
s=json.loads(subprocess.run(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=width,height,r_frame_rate,nb_frames','-of','json',fin],capture_output=True,text=True).stdout)['streams'][0]
W,H=s['width'],s['height'];num,den=map(int,s['r_frame_rate'].split('/'));fps=num/den
nfr=lambda v:int(subprocess.run(['ffprobe','-v','error','-count_frames','-select_streams','v','-show_entries','stream=nb_read_frames','-of','csv=p=0',v],capture_output=True,text=True).stdout.strip())
N=nfr(fin); P=[(p,a,a+nfr(p)-1) for p,a in P]
cles=sorted(round(float(t.strip(','))*fps) for t in subprocess.run(['ffprobe','-v','error','-select_streams','v','-skip_frame','nokey','-show_entries','frame=pts_time','-of','csv=p=0',fin],capture_output=True,text=True).stdout.split())
spans=[]
for p,a,b in sorted(P,key=lambda x:x[1]):
    k1=max(k for k in cles if k<=a); s2=[k for k in cles if k>b]; k2=min(s2) if s2 else N
    if spans and k1<=spans[-1][1]: spans[-1][1]=max(spans[-1][1],k2)
    else: spans.append([k1,k2])
print('plans',[(os.path.basename(p),a,b) for p,a,b in P],'| morceaux réencodés',spans,'| images',N)
T=tempfile.mkdtemp(dir=os.path.dirname(os.path.abspath(sortie)))
def lire(v,a=None,b=None):
    vf=['-vf',f"select='between(n\\,{a}\\,{b})'",'-vsync','0'] if a is not None else []
    pr=subprocess.Popen(['ffmpeg','-v','error','-i',v]+vf+['-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    while True:
        x=pr.stdout.read(W*H*3)
        if len(x)<W*H*3: break
        yield x
morceaux=[]; bornes=[0]
for j,(k1,k2) in enumerate(spans):
    out=f'{T}/milieu{j}.mp4'
    wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),'-i','-','-c:v','libx264','-profile:v','high','-crf',crf,'-preset','medium','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
    gens={p:lire(p) for p,a,b in P if a<k2 and b>=k1}; n=0
    for k,x in enumerate(lire(fin,k1,k2-1),start=k1):
        for p,a,b in P:
            if a<=k<=b: x=next(gens[p])
        wr.stdin.write(x); n+=1
    wr.stdin.close(); wr.wait(); print('morceau',k1,k2-1,':',n,'images')
    bornes+= [k1,k2]
coupes=sorted(set(b for b in bornes if 0<b<N))
subprocess.run(['ffmpeg','-v','error','-y','-i',fin,'-map','0:v','-c','copy','-f','segment','-segment_frames',','.join(map(str,coupes)),'-reset_timestamps','1',f'{T}/part%d.mp4'],check=True)
pts=[0]+coupes+[N]; liste=[]
for i in range(len(pts)-1):
    a=pts[i]; sp=[j for j,(k1,k2) in enumerate(spans) if k1==a]
    liste.append(f'{T}/milieu{sp[0]}.mp4' if sp else f'{T}/part{i}.mp4')
for m in liste: subprocess.run(['ffmpeg','-v','error','-y','-i',m,'-c','copy','-bsf:v','h264_mp4toannexb','-f','mpegts',m+'.ts'],check=True)
subprocess.run(['ffmpeg','-v','error','-y','-i','concat:'+'|'.join(m+'.ts' for m in liste),'-i',fin,'-map','0:v','-map','1:a?','-c','copy','-fflags','+genpts','-movflags','+faststart',sortie],check=True)
print('écrit :',sortie,'|',nfr(sortie),'images (attendu',N,')'); subprocess.run(['rm','-rf',T])
