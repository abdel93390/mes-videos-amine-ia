"""Remplace quelques images d'une vidéo finie SANS recompresser le reste (gain de temps, aucune perte ailleurs).
Usage : python3 remplacer_plan.py <finale.mp4> <plan.mp4> <premiere_image> <sortie.mp4> [--crf 18]
- plan.mp4 : les nouvelles images (même taille, même cadence), à poser à partir de <premiere_image> (numéro d'image dans finale.mp4).
- Méthode : on cherche les images clés (I) autour du plan ; seul le morceau entre ces 2 images clés est réencodé ;
  le début et la fin sont recopiés tels quels (découpe aux images clés, puis assemblage en .ts), le son est recopié.
Vérifié le 29/11/2026 (MYBEET, plan 14230-14309) : 15 083 images, durée et son identiques, écart 0,00 hors du morceau réencodé."""
import sys,os,json,subprocess,tempfile,numpy as np
fin,plan,a0,sortie=sys.argv[1],sys.argv[2],int(sys.argv[3]),sys.argv[4];crf=sys.argv[sys.argv.index('--crf')+1] if '--crf' in sys.argv else '18'
s=json.loads(subprocess.run(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=width,height,r_frame_rate','-of','json',fin],capture_output=True,text=True).stdout)['streams'][0]
W,H=s['width'],s['height'];num,den=map(int,s['r_frame_rate'].split('/'));fps=num/den
# Tout en yuv420p (le format de la vidéo finie) : les images gardées ne passent pas par le RVB, sinon elles sortaient 1 niveau plus sombres (MYBEET, 02/12/2026).
T1=W*H*3//2
raw=subprocess.run(['ffmpeg','-v','error','-i',plan,'-f','rawvideo','-pix_fmt','yuv420p','-'],capture_output=True).stdout
P=np.frombuffer(raw,np.uint8).reshape(-1,T1);b0=a0+len(P)-1
cles=[round(float(t.strip(',').split(',')[0])*fps) for t in subprocess.run(['ffprobe','-v','error','-select_streams','v','-skip_frame','nokey','-show_entries','frame=pts_time','-of','csv=p=0',fin],capture_output=True,text=True).stdout.split() if t.strip(',')]  # ffprobe écrit parfois « 0.000000, » (virgule en trop) : on la retire
k1=max(k for k in cles if k<=a0);suiv=[k for k in cles if k>b0];k2=min(suiv) if suiv else None
print(f'plan {a0}-{b0} ; morceau réencodé {k1}-{(k2 or 0)-1 if k2 else "fin"}')
T=tempfile.mkdtemp(dir=os.path.dirname(os.path.abspath(sortie)))
sel=f"between(n\\,{k1}\\,{k2-1})" if k2 else f"gte(n\\,{k1})"
raw=subprocess.run(['ffmpeg','-v','error','-i',fin,'-vf',f"select='{sel}'",'-vsync','0','-f','rawvideo','-pix_fmt','yuv420p','-'],capture_output=True).stdout
M=np.frombuffer(raw,np.uint8).reshape(-1,T1).copy();M[a0-k1:b0-k1+1]=P
wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','yuv420p','-s',f'{W}x{H}','-r',str(fps),'-i','-','-c:v','libx264','-profile:v','high','-crf',crf,'-preset','medium','-pix_fmt','yuv420p',f'{T}/milieu.mp4'],stdin=subprocess.PIPE)
for f in M:wr.stdin.write(f.tobytes())
wr.stdin.close();wr.wait()
coupes=[str(k1)]+([str(k2)] if k2 else [])
subprocess.run(['ffmpeg','-v','error','-y','-i',fin,'-map','0:v','-c','copy','-f','segment','-segment_frames',','.join(coupes),'-reset_timestamps','1',f'{T}/part%d.mp4'],check=True)
morceaux=[f'{T}/part0.mp4',f'{T}/milieu.mp4']+([f'{T}/part2.mp4'] if k2 else [])
if k1==0:morceaux=morceaux[1:]
for m in morceaux:subprocess.run(['ffmpeg','-v','error','-y','-i',m,'-c','copy','-bsf:v','h264_mp4toannexb','-f','mpegts',m+'.ts'],check=True)
subprocess.run(['ffmpeg','-v','error','-y','-i','concat:'+'|'.join(m+'.ts' for m in morceaux),'-i',fin,'-map','0:v','-map','1:a?','-c','copy','-fflags','+genpts','-movflags','+faststart',sortie],check=True)
n=subprocess.run(['ffprobe','-v','error','-count_frames','-select_streams','v','-show_entries','stream=nb_read_frames','-of','csv=p=0',sortie],capture_output=True,text=True).stdout.strip()
subprocess.run(['rm','-rf',T]);print('écrit :',sortie,'|',n,'images')
