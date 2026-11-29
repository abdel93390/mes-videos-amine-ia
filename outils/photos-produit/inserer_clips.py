"""Remplace plusieurs plans de la vidéo par des clips animés, en un seul passage.
Usage : python3 inserer_clips.py entree.mp4 sortie.mp4 "clip1.mp4:a-b;clip2.mp4:c-d:K;..."
K (facultatif) : ne garder que les K premières images du clip (à 30 i/s), puis les rejouer à l'envers (aller-retour)
si le plan est plus long, pour couper avant un défaut (étiquette déformée, yeux bizarres).
Chaque clip est mis en 1080x1920 à 30 i/s (agrandi au besoin, léger renfort de netteté) ; les images a..b de la vidéo
sont remplacées par les premières images du clip (la dernière est tenue si le clip est trop court)."""
import sys, subprocess
E, S, spec = sys.argv[1], sys.argv[2], sys.argv[3]; W, H = 1080, 1920; n = W * H * 3
plages = []
for it in spec.split(';'):
    if not it.strip(): continue
    morceaux = it.split(':'); K = None
    if len(morceaux) >= 3 and morceaux[-1].isdigit() and '-' in morceaux[-2]: K = int(morceaux.pop())
    r = morceaux.pop(); c = ':'.join(morceaux); a, b = map(int, r.split('-')); plages.append((a, b, c, K))
plages.sort()


def images(clip, nb):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', clip, '-vf',
                          f'fps=30,scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},unsharp=5:5:0.5:3:3:0.0',
                          '-frames:v', str(nb), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    out = []
    while True:
        x = p.stdout.read(n)
        if len(x) < n: break
        out.append(x)
    p.wait(); return out


re = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', E, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
w = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                      '-c:v', 'libx264', '-crf', '12', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', S], stdin=subprocess.PIPE)
k = 0; cur = None; fr = []; m = 0
while True:
    x = re.stdout.read(n)
    if len(x) < n: break
    pl = next((p for p in plages if p[0] <= k <= p[1]), None)
    if pl:
        if pl is not cur:
            cur = pl; nb = pl[1] - pl[0] + 1; fr = images(pl[2], min(nb, pl[3] or nb))
            if pl[3] and len(fr) < nb and len(fr) > 1:  # aller-retour sur la partie gardée
                aller = fr[:]; i = 0
                while len(fr) < nb: fr = fr + (aller[::-1][1:] if i % 2 == 0 else aller[1:]); i += 1
                fr = fr[:nb]
            print(f'{pl[0]}-{pl[1]} <- {pl[2]} ({len(fr)} images{", aller-retour sur " + str(pl[3]) if pl[3] else ""})', flush=True)
        if fr: x = fr[min(k - pl[0], len(fr) - 1)]; m += 1
    w.stdin.write(x); k += 1
w.stdin.close(); w.wait(); print(k, 'images,', m, 'remplacées par les clips')
