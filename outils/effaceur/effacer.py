"""Effaceur gratuit de sous-titres incrustés (à la place de Vmake).

Repère le texte blanc à contour sombre partout dans l'image (sous-titres, titres, bulles de dialogue),
puis l'efface avec LaMa (modèle d'inpainting, licence Apache 2.0), seulement autour du texte.
Ne touche pas au texte blanc posé sur un grand fond sombre (écran de montre, carton noir) : la méthode le traite autrement.
Tourne sur la machine, sans service payant.

Usage :
  python effacer.py <entree.mp4> <sortie.mp4> --modele big-lama.pt [--bande Y0 Y1] [--duree S]
                    [--apercu avant_apres.jpg] [--masque masque.mp4] [--largeur-max 480]
  --bande : ne chercher le texte qu'entre ces deux hauteurs, en pixels (sinon dans toute l'image)
  --duree : ne traiter que les S premières secondes (pour un essai rapide)
  --apercu : image avant/après de quelques moments, à regarder avant de continuer
  --masque : enregistre le masque du texte trouvé (pour vérifier le repérage)
  --largeur-max : la zone envoyée à LaMa est réduite à cette largeur au plus (vitesse) ; 0 = taille réelle
  --rectangles : efface tout le rectangle autour du texte (ancien mode, plus flou) au lieu des seules lettres
  --jaune : prend aussi les lettres JAUNES à contour sombre (sous-titres karaoké : mot dit en jaune, ex. MyBeet)
La sortie a exactement les mêmes images, la même cadence et le même son que l'entrée :
avec la méthode, l'écrire en travail/<REF>/clean_vmake.mp4 puis lancer vmake.py <dossier> --existant.
"""
import argparse, collections, json, subprocess, sys, time
import numpy as np
import cv2
import torch
from scipy import ndimage

VERSION = 'v5 (02/12/2026)'


def probe(f):
    r = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                   'stream=width,height,r_frame_rate,nb_frames:format=duration', '-of', 'json', f],
                                  capture_output=True, text=True).stdout)
    s = r['streams'][0]
    a, b = s['r_frame_rate'].split('/')
    fps = float(a) / float(b)
    n = int(s.get('nb_frames') or 0) or int(float(r['format']['duration']) * fps)
    return s['width'], s['height'], s['r_frame_rate'], fps, n


def lire(f, W, H, duree=None, vf=None):
    cmd = ['ffmpeg', '-v', 'error', '-i', f]
    if duree:
        cmd += ['-t', str(duree)]
    if vf:
        cmd += ['-vf', vf]
    cmd += ['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = W * H * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)


class Detecteur:
    """Texte blanc pur collé à un contour sombre (sous-titres classiques des pubs TikTok/Reels)."""

    def __init__(self, W, H):
        s = W / 360
        self.s = s
        self.k_sombre = np.ones((max(3, round(5 * s)),) * 2, np.uint8)
        self.k_ferm = np.ones((max(3, round(7 * s)), max(5, round(15 * s))), np.uint8)
        self.hmin, self.hmax, self.wmin = 8 * s, 80 * s, 12 * s
        self.my, self.mx = round(5 * s), round(6 * s)
        self.lettre = max(3, round(3 * s * s))
        r = max(2, round(5 * s))  # couvre le contour et l'ombre des lettres
        self.k_serre = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
        self.rectangles = False
        self.jaune = False  # v5 : lettres jaunes du karaoké aussi

    def boites(self, img, y0=0, y1=None):
        a = img[y0:y1].astype(np.int16)
        blanc = (a.min(2) > 215) & ((a.max(2) - a.min(2)) < 30)
        if self.jaune:  # jaune vif du karaoké : rouge et vert forts, bleu faible
            R, G, B = a[..., 0], a[..., 1], a[..., 2]
            blanc = blanc | ((R > 200) & (G > 170) & (R - B > 90) & (G - B > 70))
        if not blanc.any():
            return []
        sombre = a.max(2) < 90
        t = blanc & (cv2.dilate(sombre.astype(np.uint8), self.k_sombre) > 0)
        if not t.any():
            return []
        t = cv2.morphologyEx(t.astype(np.uint8), cv2.MORPH_CLOSE, self.k_ferm) > 0
        lab, _ = ndimage.label(t)
        out = []
        for sl in ndimage.find_objects(lab):
            h = sl[0].stop - sl[0].start
            w = sl[1].stop - sl[1].start
            if not (self.hmin < h < self.hmax and w > self.wmin) or w < 1.8 * h:  # une ligne de texte est plus large que haute (écarte les bouts de dessin)
                continue
            # au moins 3 lettres blanches séparées (écarte les reflets et petits objets blancs)
            lb, nl = ndimage.label(blanc[sl])
            if nl < 3 or (np.bincount(lb.ravel())[1:] >= self.lettre).sum() < 3:
                continue
            # texte posé sur du noir pur (écran de montre, carton noir) : pas un sous-titre à contour.
            # On regarde un anneau autour du texte, au-delà du contour.
            r1, r2 = round(4 * self.s), round(12 * self.s)
            A, B = max(0, sl[0].start - r2), min(t.shape[0], sl[0].stop + r2)
            C, D = max(0, sl[1].start - r2), min(t.shape[1], sl[1].stop + r2)
            anneau = np.ones((B - A, D - C), bool)
            anneau[max(0, sl[0].start - r1) - A:min(B, sl[0].stop + r1) - A,
                   max(0, sl[1].start - r1) - C:min(D, sl[1].stop + r1) - C] = False
            if anneau.any() and (a[A:B, C:D].max(2)[anneau] < 20).mean() > 0.6:  # < 20 : noir pur (un tableau noir à la craie fait 30-60)
                continue
            out.append((sl[0].start + y0, sl[0].stop + y0, sl[1].start, sl[1].stop))
        return out

    def masque(self, img, y0, y1):
        """Masque serré : seulement les lettres, leur contour et leur ombre (le décor entre les lettres reste vrai).
        Avec rectangles=True : tout le rectangle autour du texte (v1/v2, plus flou)."""
        H, W = img.shape[:2]
        m = np.zeros((H, W), np.uint8)
        for a, b, c, d in self.boites(img, y0, y1):
            A, B = max(0, a - self.my), min(H, b + self.my)
            C, D = max(0, c - self.mx), min(W, d + self.mx)
            if self.rectangles:
                m[A:B, C:D] = 1
                continue
            r = img[A:B, C:D].astype(np.int16)
            lettres = (r.min(2) > 170) & ((r.max(2) - r.min(2)) < 40)  # blanc et bords adoucis des lettres
            if self.jaune:  # jaune et ses bords adoucis
                lettres |= (r[..., 0] > 150) & (r[..., 1] > 120) & (r[..., 0] - r[..., 2] > 60) & (r[..., 1] - r[..., 2] > 45)
            m[A:B, C:D] |= cv2.dilate(lettres.astype(np.uint8), self.k_serre)
        return m > 0


def reperer(f, W, H, det, duree, y0, y1):
    """Contrôle rapide (2 images par seconde) : où le texte apparaît-il ?"""
    nb = avec = 0
    hauteurs = []
    for img in lire(f, W, H, duree, vf='fps=2'):
        nb += 1
        bx = det.boites(img, y0, y1)
        if bx:
            avec += 1
            hauteurs += [(a + b) // 2 for a, b, c, d in bx]
    return nb, avec, hauteurs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('entree')
    ap.add_argument('sortie')
    ap.add_argument('--modele', required=True)
    ap.add_argument('--bande', nargs=2, type=int)
    ap.add_argument('--duree', type=float)
    ap.add_argument('--apercu')
    ap.add_argument('--masque')
    ap.add_argument('--largeur-max', type=int, default=480)
    ap.add_argument('--fils', type=int, default=0, help='threads CPU (0 = tous)')
    ap.add_argument('--rectangles', action='store_true', help='effacer tout le rectangle autour du texte (ancien mode, plus flou)')
    ap.add_argument('--jaune', action='store_true', help='prendre aussi les lettres jaunes (sous-titres karaoké)')
    o = ap.parse_args()
    t0 = time.time()
    if o.fils:
        torch.set_num_threads(o.fils)
    W, H, FPS, fps, N = probe(o.entree)
    if o.duree:
        N = min(N, int(round(o.duree * fps)))
    det = Detecteur(W, H)
    det.rectangles = o.rectangles
    det.jaune = o.jaune
    print(f'effaceur {VERSION} : {W}x{H}, {N} images, {N / fps:.0f} s', flush=True)

    y0, y1 = o.bande if o.bande else (0, H)
    nb, avec, hauteurs = reperer(o.entree, W, H, det, o.duree, y0, y1)
    if not avec:
        print('AUCUN sous-titre blanc à contour trouvé : cet effaceur ne sait pas traiter ce style de texte.')
        sys.exit(3)
    tiers = np.histogram(hauteurs, bins=3, range=(0, H))[0]
    print(f'texte repéré sur {avec} des {nb} images contrôlées (haut / milieu / bas de l\'image : '
          f'{tiers[0]} / {tiers[1]} / {tiers[2]} lignes)', flush=True)

    model = torch.jit.load(o.modele, map_location='cpu').eval()
    ctx = round(40 * det.s)
    k_dil = np.ones((max(3, round(3 * det.s)),) * 2, np.uint8)
    k_groupe = np.ones((2 * ctx + 1, 2 * ctx + 1), np.uint8)

    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', FPS, '-i', '-']
    cmd += (['-t', str(o.duree)] if o.duree else []) + ['-i', o.entree, '-map', '0:v', '-map', '1:a?', '-c:v', 'libx264',
                                                         '-crf', '16', '-pix_fmt', 'yuv420p', '-c:a', 'copy', o.sortie]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    menc = None
    if o.masque:
        menc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', f'{W}x{H}', '-r', FPS,
                                 '-i', '-', '-c:v', 'libx264', '-qp', '0', '-pix_fmt', 'yuv420p', o.masque], stdin=subprocess.PIPE)

    cibles = [int(N * k / 7) for k in range(1, 7)]
    apercus = []
    stats = {'images': 0, 'avec_texte': 0}
    t_dernier = t0

    def effacer_zone(img, new, mb):
        ys, xs = np.where(mb)
        a, b = max(0, ys.min() - ctx), min(H, ys.max() + 1 + ctx)
        c, d = max(0, xs.min() - ctx), min(W, xs.max() + 1 + ctx)
        crop = img[a:b, c:d]
        mm = mb[a:b, c:d]
        f = 1.0
        if o.largeur_max and (d - c) > o.largeur_max:
            f = o.largeur_max / (d - c)
        if f < 1:
            cw, ch = max(8, round((d - c) * f)), max(8, round((b - a) * f))
            x_in = cv2.resize(crop, (cw, ch), interpolation=cv2.INTER_AREA)
            m_in = cv2.resize(mm.astype(np.uint8), (cw, ch), interpolation=cv2.INTER_NEAREST) > 0
            m_in = ndimage.binary_dilation(m_in, np.ones((3, 3)))
        else:
            x_in, m_in = crop, mm
        hp, wp = ((x_in.shape[0] + 7) // 8) * 8, ((x_in.shape[1] + 7) // 8) * 8
        xp = np.pad(x_in, ((0, hp - x_in.shape[0]), (0, wp - x_in.shape[1]), (0, 0)), mode='symmetric')
        mp = np.pad(m_in, ((0, hp - m_in.shape[0]), (0, wp - m_in.shape[1])))
        x = torch.from_numpy(xp).permute(2, 0, 1)[None].float() / 255
        with torch.inference_mode():
            y = model(x, torch.from_numpy(mp).float()[None, None])
        y = (y.clamp(0, 1) * 255).byte()[0].permute(1, 2, 0).numpy()[:x_in.shape[0], :x_in.shape[1]]
        if f < 1:
            y = cv2.resize(y, (d - c, b - a), interpolation=cv2.INTER_CUBIC)
        bord = cv2.GaussianBlur(mm.astype(np.float32), (5, 5), 0)[..., None]
        new[a:b, c:d] = (y * bord + new[a:b, c:d] * (1 - bord)).astype(np.uint8)

    def effacer(img, m):
        mb = cv2.dilate(m.astype(np.uint8), k_dil) > 0
        # chaque groupe de texte (titre en haut, bulle, sous-titre…) est effacé à part
        groupes, ng = ndimage.label(cv2.dilate(mb.astype(np.uint8), k_groupe) > 0)
        new = img.copy()
        for g in range(1, ng + 1):
            effacer_zone(img, new, mb & (groupes == g))
        return new

    def sortir(i, img, m):
        nonlocal t_dernier
        res = img
        if m.any():
            stats['avec_texte'] += 1
            res = effacer(img, m)
            if cibles and i >= cibles[0]:
                cibles.pop(0)
                apercus.append((img, res))
        enc.stdin.write(res.tobytes())
        if menc:
            menc.stdin.write((m * 255).astype(np.uint8).tobytes())
        stats['images'] += 1
        if time.time() - t_dernier > 60:
            t_dernier = time.time()
            fait = stats['images'] / max(N, 1)
            reste = (time.time() - t0) / max(fait, 1e-3) * (1 - fait)
            print(f'  {100 * fait:.0f} % ({stats["images"]}/{N} images), encore environ {reste / 60:.0f} min', flush=True)

    # chaque image prend le masque réuni des 2 images d'avant et des 2 d'après (texte qui apparaît en fondu)
    buf = collections.deque()  # (indice, image, masque)
    lu = sorti = 0

    def sortir_suivante():
        nonlocal sorti
        base = buf[0][0]
        img = buf[sorti - base][1]
        m = np.zeros((H, W), bool)
        for j, _, mj in buf:
            if abs(j - sorti) <= 2:
                m |= mj
        sortir(sorti, img, m)
        sorti += 1
        while buf and buf[0][0] < sorti - 2:
            buf.popleft()

    for img in lire(o.entree, W, H, o.duree):
        buf.append((lu, img, det.masque(img, y0, y1)))
        lu += 1
        while sorti + 2 < lu:
            sortir_suivante()
    while sorti < lu:
        sortir_suivante()

    enc.stdin.close()
    enc.wait()
    if menc:
        menc.stdin.close()
        menc.wait()
    if o.apercu and apercus:
        # paires avant | après, 3 paires par rangée
        paires = []
        for avant, apres in apercus:
            sep = np.full((H, max(4, W // 60), 3), 255, np.uint8)
            paires.append(np.hstack([avant, sep, apres]))
        while len(paires) % 3:
            paires.append(np.full_like(paires[0], 255))
        blanc_v = np.full((paires[0].shape[0], max(12, W // 20), 3), 255, np.uint8)
        rangees = [np.hstack([paires[i], blanc_v, paires[i + 1], blanc_v, paires[i + 2]]) for i in range(0, len(paires), 3)]
        blanc_h = np.full((max(12, H // 40), rangees[0].shape[1], 3), 255, np.uint8)
        planche = np.vstack([x for r in rangees for x in (r, blanc_h)][:-1])
        if planche.shape[1] > 1600:
            f = 1600 / planche.shape[1]
            planche = cv2.resize(planche, (1600, round(planche.shape[0] * f)), interpolation=cv2.INTER_AREA)
        cv2.imwrite(o.apercu, cv2.cvtColor(planche, cv2.COLOR_RGB2BGR))
    duree = time.time() - t0
    print(f'fini : {stats["images"]} images, texte effacé sur {stats["avec_texte"]}, en {duree / 60:.1f} min '
          f'({duree / max(stats["images"] / fps, 1e-3):.1f} fois la durée de la vidéo)')
    if stats['images'] != N:
        print(f'ATTENTION : {stats["images"]} images écrites pour {N} annoncées par la vidéo')


if __name__ == '__main__':
    main()
