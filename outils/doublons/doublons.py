#!/usr/bin/env python3
"""Trouve, dans de nouvelles pubs, les images déjà vues dans des vidéos déjà faites (empreinte dHash 16x16). v1
Usage : python3 doublons.py <dossier des nouvelles vidéos> <vidéo ou dossier de référence> [...]
        [--paires <nouvelle.mp4> <référence.mp4> <sortie.jpg>]   (image côte à côte des images qui se ressemblent)
Les dossiers de référence sont fouillés en entier (*.mp4). Gratuit, quelques minutes pour une centaine de vidéos.
"""
import subprocess, sys, os, glob, numpy as np

SEUIL = 40   # bits différents sur 256 : au-dessous, même image (recolorée, recompressée ou sous-titrée compris)


def empreintes(f, fps=2):
    # bande du milieu seulement (les sous-titres et bandeaux sont souvent en haut ou en bas)
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vf', f'fps={fps},crop=iw:ih*0.7:0:ih*0.15,scale=17:16,format=gray',
                        '-f', 'rawvideo', '-'], capture_output=True)
    a = np.frombuffer(r.stdout, np.uint8)
    n = len(a) // (17 * 16)
    a = a[:n * 17 * 16].reshape(n, 16, 17).astype(np.int16)
    return np.packbits((a[:, :, 1:] > a[:, :, :-1]).reshape(n, -1), axis=1)


def distances(e, r):
    return np.unpackbits(e[:, None, :] ^ r[None, :, :], axis=2).sum(2)


def paires(new, ref, out):
    from PIL import Image, ImageDraw, ImageFont
    def image(f, t, w=180, h=320):
        r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', f, '-frames:v', '1', '-vf', f'scale={w}:{h}',
                            '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
        return Image.frombytes('RGB', (w, h), r.stdout) if len(r.stdout) == w * h * 3 else Image.new('RGB', (w, h))
    en, er = empreintes(new), empreintes(ref)
    d = distances(en, er)
    k, m = d.argmin(1), d.min(1)
    idx = [i for i in range(len(en)) if m[i] <= SEUIL]
    idx = idx[::max(1, len(idx) // 6)][:6] or [0]
    pol = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'polices', 'Poppins-Bold.ttf')
    F = ImageFont.truetype(pol, 16)
    W = Image.new('RGB', (len(idx) * 370 + 10, 370), 'white'); D = ImageDraw.Draw(W)
    for j, i in enumerate(idx):
        W.paste(image(new, i / 2), (10 + j * 370, 40)); W.paste(image(ref, k[i] / 2), (195 + j * 370, 40))
        D.text((10 + j * 370, 8), 'nouvelle %.1f s | déjà %.1f s (%d)' % (i / 2, k[i] / 2, m[i]), font=F, fill='black')
    W.save(out)


def main():
    if '--paires' in sys.argv:
        i = sys.argv.index('--paires'); paires(*sys.argv[i + 1:i + 4]); return
    nouv = sys.argv[1]
    refs = []
    for a in sys.argv[2:]:
        refs += sorted(glob.glob(os.path.join(a, '**', '*.mp4'), recursive=True)) if os.path.isdir(a) else [a]
    nouv_f = sorted(glob.glob(os.path.join(nouv, '*.mp4'))) if os.path.isdir(nouv) else [nouv]
    refs = [r for r in dict.fromkeys(refs) if os.path.abspath(r) not in map(os.path.abspath, nouv_f)]
    R, noms = [], []
    for r in refs:
        e = empreintes(r, 1); R.append(e); noms += [r] * len(e)
    R = np.concatenate(R)
    print(len(refs), 'vidéos de référence,', len(R), 'images', flush=True)
    for f in nouv_f:
        e = empreintes(f, 2)
        d = distances(e, R)
        k, m = d.argmin(1), d.min(1)
        vu = m <= SEUIL
        src = {}
        for i in np.where(vu)[0]:
            src.setdefault(noms[k[i]], []).append(i / 2)
        print('%s : %d/%d images déjà vues (%.0f %%)' % (os.path.basename(f), vu.sum(), len(e), 100 * vu.mean()))
        for n, t in sorted(src.items(), key=lambda x: -len(x[1]))[:3]:
            print('    %s : %d images, à %s s' % (n, len(t), ', '.join('%.1f' % x for x in t[:8])))


if __name__ == '__main__':
    main()
