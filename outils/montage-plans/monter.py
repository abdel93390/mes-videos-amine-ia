#!/usr/bin/env python3
"""Monte une pub 1080x1920 (ou 4:5 avec FORMAT=45) à partir d'un plan JSON : plans des vidéos sources, textes, voix off ElevenLabs en cache, musique, écran de fin. v14 (16/12/2026 : bandeau d'origine refait en français, fond élargi des sous-titres, bases « …ia » sans unsharp ; détails : JOURNAL v14)
Mode d'emploi : LISEZMOI.md (copier ce fichier dans travail/<REF>/kit/ et remplir BASES).

Usage : python3 monter.py plan.json            -> rendu/<nom>.mp4 + rendu/<nom>_planche.jpg
Plan JSON :
{
  "nom": "V1_thermique",
  "plans": [
    {"src": "thermique", "debut": 0, "fin": 3.6, "texte": "Elle a **TOUJOURS** froid ?", "pos": "haut",
     "zoom": 1.06, "vitesse": 1.0, "cadre": [x, y, w, h]},
    ...
  ],
  "fin": {"src": "annualtake28", "debut": 25.2, "fin": 28.0,
          "lignes": ["Le cadeau parfait", "pour ceux qui ont toujours froid"], "bouton": "Commandez le vôtre"},
  "musique": "noel"   (ou "douce", "aucune"),
  "voix_id": "6vTyAgAT8PncODBcLjRf"   (facultatif : voix ElevenLabs ; défaut = Claire, chaleureuse)
}
- voix (dans un plan, facultatif) : phrase française dite par la voix off pendant ce plan (ElevenLabs, mise en cache).
  Si la phrase dure plus que le plan, le plan est allongé tout seul (fin repoussée dans la base, sinon ralenti) : le message
  "allongé" le signale. Compte environ 14 caractères par seconde.
- src : nom court d'une base (voir BASES) ; debut/fin en secondes DANS la base.
- texte : **mot** = en jaune. Pas d'emoji (police sans emoji). Une ligne vide possible avec \n.
- pos : "haut" (y≈300), "milieu" (y≈900), "bas" (y≈1450). zoom : zoom lent du début à la fin du plan (1.0 = fixe).
- fin_max (plan ou "fin") : fin à ne jamais dépasser en allongeant le plan pour sa voix (coupure de scène dans la base) : au-delà, la dernière image est figée.
- voix_ctx (plan) : texte de contexte pour les autres phrases (l'ancien texte d'une phrase changée, ou '' pour une phrase ajoutée) : les autres phrases restent en cache, rien n'est repayé.
- y45 (plan) : version 4:5 seulement, partie gardée en hauteur (0 = haut, 0.5 = milieu par défaut, 1 = bas), ex. visage coupé en haut -> 0.
- voix_avant_plus (plan ou "fin") : plan à voix RETIRÉ juste avant celui-ci : mettre son texte ici ET dans "voix_ctx" de ce plan -> toutes les voix restent en cache (0 caractère).
- "appel" (dans "fin") : phrase d'appel au-dessus de la marque (\n = ligne, **mot** en jaune) ; "garanties" : petite ligne sous le site.
- vitesse : 1.0 normal ; 1.25 accélère un peu (plan long) ; 0.8 ralentit.
RÉGLAGES EN PLUS (outil commun v3) :
- "y" (plan) : centre vertical du texte en pixels (remplace pos).
- "filtre" (plan) : filtre ffmpeg en plus, en coordonnées de la base (ex. delogo d'un emoji resté), avant le recadrage.
- "voix_plans" (plan) : la phrase dure sur N plans (celui-ci + les suivants) ; seul le dernier du groupe est allongé si besoin.
- "accroche" (niveau plan JSON) : nombre de premiers éléments = accroche. Le contexte de voix des phrases suivantes
  ne contient pas l'accroche : deux pubs au même corps et à l'accroche différente partagent le cache de voix.
- "y_lignes" (dans "fin") : centre vertical des lignes de fin (défaut 760), le bouton suit dessous.
- "site" (dans "fin") : adresse du site écrite sous le bouton (ex. "velyzio.com").
- option --voix : génère / lit seulement les voix et affiche leur durée (rien n'est monté).
- "fond" (facultatif, niveau plan JSON et/ou plan par plan) : {"x0", "x1", "y0", "y1", "alpha"} en 1080x1920 : un seul fond noir
  arrondi pour toutes les lignes, élargi à ces bornes (ex. toute la largeur de l'ancien sous-titre), opacité alpha (défaut 165).
  Sans cette clé, fond par ligne comme avant (rendu identique). Ajouté pour R39 (16/12 soir).
- "bandeau" (niveau plan JSON) : {"texte", "rect_src": [x0, y0, x1, y1], "taille", "rayon"} en pixels de la SOURCE : bandeau blanc
  à texte noir posé exactement sur un bandeau d'origine fixe (ex. sous-titres italiens dans une boîte blanche), quel que soit
  le recadrage du plan (emoji en couleur possibles). "bandeau_texte" (plan) : texte propre à ce plan ; "sans_bandeau": true
  (plan ou "fin") : pas de bandeau sur ce plan (ex. fin recadrée où la boîte d'origine sort du cadre).
- Base dont le nom finit par « ia » (passée à l'IA de netteté, 1080x1920) : aucun unsharp ajouté (sinon halos) ; les coordonnées
  du plan (cadre, filtre, bandeau rect_src/taille/rayon) sont celles de cette base (x1,5 depuis une source 720x1280).
"""
import json, os, subprocess, sys, tempfile, shutil, hashlib, urllib.request, atexit
from PIL import Image, ImageDraw, ImageFont, ImageFilter

K = os.path.dirname(os.path.abspath(__file__))
CH = os.path.dirname(K)
W, H, FPS = 1080, 1920, 30
# FORMAT=45 (variable d'environnement) : version 4:5 1080x1350 pour le fil d'actualité ; textes et fin replacés, sortie <nom>_4x5.mp4
# FORMAT=34 : version 3:4 1080x1440, même logique (sortie <nom>_3x4.mp4) ; y45 vaut aussi pour elle
FMT = os.environ.get('FORMAT', '')
F45 = FMT in ('45', '34')
if F45:
    H = 1440 if FMT == '34' else 1350
POL = '/home/user/mes-videos-amine-ia/outils/polices/'
FB = POL + 'Poppins-Bold.ttf'
JAUNE = (255, 214, 10)

# bases : fichier, recadrage de la source (x, y, w, h) avant agrandissement, filtre en plus
BASES = {
    'p01': (CH + '/vm/01/clean_vmake.mp4', None, ''),   # 01 Costco + rose avion/bureau/marché/feu (14,9 s, 30 i/s)
    'p05': (CH + '/vm/05/clean_vmake.mp4', None, ''),   # 05 « ma femme a toujours froid », bordeaux (31,5 s, 25 i/s)
    'p06': (CH + '/vm/06/clean_vmake.mp4', None, ''),   # 06 mamans gelées, rose roulé (18,6 s, 30 i/s)
    'p09': (CH + '/vm/09/clean_vmake.mp4', None, ''),   # 09 people you love, beige (30,2 s, 30 i/s)
    'p10': (CH + '/vm/10/clean_vmake.mp4', None, ''),   # 10 perfect gift, mamie fauteuil (28,1 s, 30 i/s)
    'moony': ('/home/user/travail/CHALE/vm/07_moonycozy/clean_vmake.mp4', None, ''),  # avion rose (américaine), propre
    # 15/12 : bases recolorées (couleurs de l'élève) et nettoyées
    'tl': ('/home/user/travail/CH16/couleurs/01/clean_couleurs.mp4', None, ''),   # Thermallegs, rouge -> bordeaux (23,1 s)
    'tp4': ('/home/user/travail/CH16/couleurs/03/clean_couleurs.mp4', None, ''),  # Thermalpant mamie + fille, 3 couleurs, boutons sans « 45 » (28,2 s)
    'p08': (CH + '/vm/08/clean_vmake.mp4', None, ''),                            # Luvane tribunes, camel (33,2 s)
    'g1': (CH + '/vm/g1/clean_vmake.mp4', None, ''),                              # MyVando maman voyageuse, crème (16,4 s)
    'tp2': ('/home/user/travail/CH16/couleurs/05/clean_couleurs.mp4', None, ''),  # Thermalpant papi mamie, vert -> olive (28,7 s)
    'sp': ('/home/user/travail/CH16/couleurs/snowpal/clean_couleurs.mp4', None, ''),  # snowpal (V5) nettoyé, menthe -> olive (31,1 s)
    'a1': ('/home/user/travail/CH16/couleurs/a1/clean_couleurs.mp4', None, ''),   # Alyssa 1597326328745230 (28,2 s)
    'a2': ('/home/user/travail/CH16/couleurs/a2/clean_couleurs.mp4', None, ''),               # Alyssa 1636685304240298 (30,2 s)
    't6': ('/home/user/travail/CH16/couleurs/t6/clean_couleurs.mp4', None, ''),   # Thermalpant 1511914807513808, vrais clients : rouge -> bordeaux, camel -> beige, bouton rouge -> noir (21,3 s)
    't11': ('/home/user/travail/CH16/couleurs/t11/clean_couleurs.mp4', None, ''),   # Thermalpant 1169965802293942, bureau + chien + olive ; rouge vif -> bordeaux (38,7 s)
    'al17': ('/home/user/travail/CH16/couleurs/al17/clean_couleurs.mp4', None, ''),   # Alyssa 1787856428940050 (Vmake + boutons noirs), marché de Noël (26,9 s)
    'nb10': ('/home/user/travail/CH16/couleurs/nb10/clean_couleurs.mp4', None, ''),   # Nonberry 1031996386610479 (Vmake + boutons noirs ; 4,37-7,5 = marque CozyKind, à couper) (25,0 s)
    'sp17': ('/home/user/travail/CH16/couleurs/sp17/clean_couleurs.mp4', None, ''),  # SnowPal 1853560332447226 (sans texte ; boutons noirs suivis) (22,3 s)
    'lv18': ('/home/user/travail/CH16/couleurs/lv18/clean_couleurs.mp4', [18, 0, 684, 1216], ''),  # Luvane 1454915969976109 (mention légale en bas recadrée ; boutons noirs) (24,2 s)
    'sp19': ('/home/user/travail/CH16/couleurs/sp19/clean_couleurs.mp4', None, ''),  # SnowPal 1166423765726005 (sans texte ; boutons noirs suivis) (29,3 s)
    'tl20': ('/home/user/travail/CH16/couleurs/tl20/clean_couleurs.mp4', None, ''),  # Thermallegs 1833887134480169 (0-14 s seulement : après, capuche) (26,9 s)
    'ha14': ('/home/user/travail/CH16/couleurs/ha14/base1080.mp4', None, ''),  # House of Aspen 1176104654985516 (Vmake ; camel -> beige, rouge -> bordeaux ; bandeau « Livraison offerte / Chaud en 15 secondes » refait ; 9-10,57 gros plan bouton allumé, à couper) (14 s)
    'mk10': ('/home/user/travail/CH16/couleurs/mk10/clean_couleurs.mp4', None, ''),
    # 16/12 : pubs reçues de l'agent de recherche (sans Vmake : abonnement fini)
    'n02': ('/home/user/travail/CH17/n02/base.mp4', None, ''),       # Norra 1059212360522302 (effaceur gratuit ; déjà en français) (32,5 s)
    'g04': (CH + '/vm/g04/src.mp4', None, ''),               # GoldenAura 2970759473299364 (bandeau français d'origine gardé ; 25,2+ = écran promo, à couper) (26,9 s)
    'th05': ('/home/user/travail/CH17/recu/05_Thermallegs_1722028042608314.mp4', None, ''),  # Thermallegs 1722028042608314 (aucun texte) (30,0 s)
    'mo06': ('/home/user/travail/CH17/mo06/sans_citrouilles.mp4', None, ''),   # Monera 1866286034525713 (plans 8 et 10 coupés, citrouilles effacées ; bandeau italien -> "bandeau") (26,4 s)
    'mo06src': (CH + '/vm/mo06/src.mp4', None, ''),
    'lv07': ('/home/user/travail/CH17/lv07/base.mp4', [60, 0, 650, 1156], ''),   # Luvane 1493724589525438 (mention légale + compteur recadrés ; 31+ = « Get Yours Now », à couper) (34,3 s)
    'dd09': ('/home/user/travail/CH17/dd09/base.mp4', None, ''),
    # 16/12 soir : bases passées à l'IA de netteté (1080x1920) -> coordonnées des plans (cadre, filtre, bandeau) x1,5
    'g04b': ('/home/user/travail/CH17/qualite/R35/g04_sans_logo.mp4', None, ''),   # g04 avec le logo du gobelet effacé (images 606-698)
    'th05ia': ('/home/user/travail/CH17/ia/th05/base_ia.mp4', None, ''),
    'mo10ia': ('/home/user/travail/CH17/ia/mo10/base_ia.mp4', None, ''),
    'mo06ia': ('/home/user/travail/CH17/ia/mo06/base_ia.mp4', None, ''),
    'dd09ia': ('/home/user/travail/CH17/ia/dd09/base_ia.mp4', None, ''),
    'mo10': (CH + '/vm/mo10/src.mp4', None, ''),            # Monera 1421682363098672 (boîte blanche de sous-titres fixe 67-652 x 960-1071 -> "bandeau" + "bandeau_texte" ; rouge framboise et taupe évités) (66,5 s)     # Dodorado 2850379125358292 (effaceur gratuit) (37,5 s)  # McKie Rae 1023876057403638 (Vmake ; 0-3 s = carton « cozy scrub » + châles roses, à couper ; boutons verts -> noirs) (15,1 s)
}
MUSIQUES = {'noel': K + '/musique_el/noel.mp3', 'douce': K + '/musique_el/douce.mp3'}   # ElevenLabs Music
for _m in list(MUSIQUES):   # copie rangée dans le dépôt : outils/montage-plans/musique/<nom>.mp3
    if not os.path.exists(MUSIQUES[_m]) and os.path.exists(K + '/musique/' + _m + '.mp3'):
        MUSIQUES[_m] = K + '/musique/' + _m + '.mp3'
VOIX_DEFAUT = '6vTyAgAT8PncODBcLjRf'   # Claire (ElevenLabs, française, chaleureuse)
CACHE_VOIX = K + '/voix_cache'


def duree_fichier(f):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f],
                                capture_output=True, text=True).stdout.strip())


def voix_tts(texte, voix_id, avant='', apres=''):
    """Phrase française ElevenLabs (cache), silences du début et de la fin retirés -> wav 48 kHz."""
    os.makedirs(CACHE_VOIX, exist_ok=True)
    reglages = {'stability': 0.45, 'similarity_boost': 0.8, 'style': 0.3, 'use_speaker_boost': True}
    cle = hashlib.sha1(json.dumps([texte, voix_id, avant, apres, reglages], ensure_ascii=False).encode()).hexdigest()[:16]
    mp3 = os.path.join(CACHE_VOIX, cle + '.mp3'); wav = os.path.join(CACHE_VOIX, cle + '.wav')
    if not os.path.exists(wav):
        if not os.path.exists(mp3):
            if os.environ.get('CACHE_SEUL'):
                sys.exit('PAS EN CACHE (rien payé, arrêt) : %s' % texte)
            corps = {'text': texte, 'model_id': 'eleven_multilingual_v2', 'voice_settings': reglages}
            if avant: corps['previous_text'] = avant
            if apres: corps['next_text'] = apres
            req = urllib.request.Request('https://api.elevenlabs.io/v1/text-to-speech/%s?output_format=mp3_44100_192' % voix_id,
                                         data=json.dumps(corps).encode(), method='POST',
                                         headers={'xi-api-key': os.environ.get('ELEVENLABS_API_KEY', 'cloud'),
                                                  'Content-Type': 'application/json'})
            try:
                data = urllib.request.urlopen(req, timeout=120).read()
            except urllib.error.HTTPError as e:
                sys.exit('ElevenLabs refuse (%s) : %s' % (e.code, e.read()[:300]))
            open(mp3 + '.tmp', 'wb').write(data); os.replace(mp3 + '.tmp', mp3)
        af = ('silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03,areverse,'
              'silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', mp3, '-af', af, '-ar', '48000', '-ac', '1', wav + '.tmp.wav'], check=True)
        os.replace(wav + '.tmp.wav', wav)
    return wav, duree_fichier(wav)


def police(t):
    return ImageFont.truetype(FB, t)


def morceaux(ligne):
    """'a **b** c' -> [(texte, jaune?)]"""
    out, j = [], False
    for i, p in enumerate(ligne.split('**')):
        if p:
            out.append((p, i % 2 == 1))
    return out


def fond_du_plan(plan, p):
    """clé facultative "fond" (plan entier et/ou plan par plan, le plan l'emporte) ; absente -> None (rendu inchangé)"""
    if not plan.get('fond') and not p.get('fond'):
        return None
    return dict(plan.get('fond') or {}, **(p.get('fond') or {}))


def calque_texte(texte, pos, taille=76, y=None, fond=None):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if not texte:
        return im
    d = ImageDraw.Draw(im)
    f = police(taille)
    # coupe en lignes de 900 px max
    lignes = []
    for brut in texte.split('\n'):
        mots, cur = brut.split(' '), ''
        for m in mots:
            essai = (cur + ' ' + m).strip()
            if d.textlength(essai.replace('**', ''), font=f) > 900 and cur:
                lignes.append(cur); cur = m
            else:
                cur = essai
        lignes.append(cur)
    # gras ouvert sur une ligne et fermé sur la suivante : on referme proprement
    fix, ouvert = [], False
    for l in lignes:
        l2 = ('**' if ouvert else '') + l
        if l2.count('**') % 2 == 1:
            l2 += '**'; ouvert = True
        else:
            ouvert = False
        fix.append(l2)
    lignes = fix
    hl = int(taille * 1.28)
    if F45:
        yc = int(round(int(y) * H / 1920)) if y is not None else int(round({'haut': 200, 'milieu': 640, 'bas': 1080}.get(pos, 200) * H / 1350))
    else:
        yc = int(y) if y is not None else {'haut': 330, 'milieu': 900, 'bas': 1460}.get(pos, 330)
    y0 = yc - hl * len(lignes) // 2
    rects = []
    for k, l in enumerate(lignes):
        parts = morceaux(l)
        lw = sum(d.textlength(t, font=f) for t, _ in parts)
        x = (W - lw) / 2; y = y0 + k * hl
        bb = d.textbbox((x, y), ''.join(t for t, _ in parts), font=f)
        rects.append((bb[0] - 30, y - 10, bb[0] + lw + 30, y + hl - 4))
    if fond:   # (R39) un seul fond pour toutes les lignes, élargi à [x0, x1] (et [y0, y1] si donnés, en 1080x1920), opacité alpha
        ech = (H / 1920) if F45 else 1.0
        fx0 = min([r[0] for r in rects] + ([fond['x0']] if 'x0' in fond else []))
        fx1 = max([r[2] for r in rects] + ([fond['x1']] if 'x1' in fond else []))
        fy0 = min([r[1] for r in rects] + ([int(round(fond['y0'] * ech))] if 'y0' in fond else []))
        fy1 = max([r[3] for r in rects] + ([int(round(fond['y1'] * ech))] if 'y1' in fond else []))
        d.rounded_rectangle((fx0, fy0, fx1, fy1), radius=int(fond.get('rayon', 26)), fill=(0, 0, 0, int(fond.get('alpha', 165))))
    else:
        for r in rects:
            d.rounded_rectangle(r, radius=26, fill=(0, 0, 0, 165))
    for k, l in enumerate(lignes):
        parts = morceaux(l)
        lw = sum(d.textlength(t, font=f) for t, _ in parts)
        x = (W - lw) / 2; y = y0 + k * hl
        for t, jaune in parts:
            d.text((x, y), t, font=f, fill=JAUNE if jaune else (255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0))
            x += d.textlength(t, font=f)
    return im


def calque_fin(lignes, bouton, yl=760, site='', offre='', appel='', garanties='', appel_taille=60):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 110))
    d = ImageDraw.Draw(im)
    f = police(84); hl = 112
    if F45 and appel:   # en 3:4 / 4:5 avec phrase d'appel : même place relative, le contrôle du bas fait remonter si besoin
        yl = int(round(int(yl) * H / 1920)) + 40
        appel_taille = int(int(appel_taille) * 0.9)
    elif F45:
        yl = min(max(int(round(int(yl) * H / 1920)), int(330 * H / 1350)), int(840 * H / 1350))
    y = int(yl) - hl * len(lignes) // 2
    if appel:   # garder la phrase d'appel dans l'image (haut) et le site (bas)
        ha0 = int(int(appel_taille) * 1.36); haut = y - 40 - ha0 * len(appel.split('\n'))
        if haut < 100:
            y += 100 - haut
        bas = y + hl * len(lignes) + (90 + 130 if bouton else 0) + (40 + 70 if site else 0)
        if bas > H - 60:
            y -= bas - (H - 60)
    if offre:   # étiquette rouge au-dessus de la marque (ex. « -50 % en ce moment »)
        fo = police(66); parts = morceaux(offre); ow = sum(d.textlength(t, font=fo) for t, _ in parts)
        ox0, oy0 = (W - ow) / 2 - 44, y - 150
        d.rounded_rectangle((ox0, oy0, ox0 + ow + 88, oy0 + 112), radius=26, fill=(214, 32, 48, 255))
        x = ox0 + 44
        for t, jaune in parts:
            d.text((x, oy0 + 16), t, font=fo, fill=JAUNE if jaune else (255, 255, 255))
            x += d.textlength(t, font=fo)
    if appel:   # phrase d'appel au-dessus de la marque, style des textes (fond sombre, **mot** en jaune), \n = ligne
        fa = police(int(appel_taille)); ha = int(int(appel_taille) * 1.36); la = appel.split('\n'); ya = y - 40 - ha * len(la)
        for k, l in enumerate(la):
            parts = morceaux(l); lw = sum(d.textlength(t, font=fa) for t, _ in parts); x = (W - lw) / 2
            d.rounded_rectangle((x - 26, ya + k * ha - 6, x + lw + 26, ya + (k + 1) * ha - 2), radius=22, fill=(0, 0, 0, 170))
        for k, l in enumerate(la):
            parts = morceaux(l); lw = sum(d.textlength(t, font=fa) for t, _ in parts); x = (W - lw) / 2
            for t, jaune in parts:
                d.text((x, ya + k * ha), t, font=fa, fill=JAUNE if jaune else (255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
                x += d.textlength(t, font=fa)
    for l in lignes:
        parts = morceaux(l); lw = sum(d.textlength(t, font=f) for t, _ in parts); x = (W - lw) / 2
        for t, jaune in parts:
            d.text((x, y), t, font=f, fill=JAUNE if jaune else (255, 255, 255), stroke_width=5, stroke_fill=(0, 0, 0))
            x += d.textlength(t, font=f)
        y += hl
    if bouton:
        fb = police(70); bw = d.textlength(bouton, font=fb)
        bx0, by0 = (W - bw) / 2 - 60, y + 90
        d.rounded_rectangle((bx0, by0, bx0 + bw + 120, by0 + 130), radius=65, fill=(255, 214, 10, 255))
        d.text((bx0 + 60, by0 + 22), bouton, font=fb, fill=(20, 20, 20))
        y = by0 + 130
    if site:
        fs = police(58); sw = d.textlength(site, font=fs)
        d.text(((W - sw) / 2, y + 40), site, font=fs, fill=(255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0))
        y += 40 + 70
    if garanties:   # petite ligne sous le site (ex. « Livraison offerte · Satisfait ou remboursé »)
        fg = police(44); parts = morceaux(garanties); gw = sum(d.textlength(t, font=fg) for t, _ in parts); x = (W - gw) / 2
        for t, jaune in parts:
            d.text((x, y + 20), t, font=fg, fill=JAUNE if jaune else (255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
            x += d.textlength(t, font=fg)
    return im


EMOJI = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'
_dims = {}


def dims_base(base):
    f = BASES[base][0]
    if f not in _dims:
        r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                            '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.strip().split(',')
        _dims[f] = (int(r[0]), int(r[1]))
    return _dims[f]


def vers_sortie(base, p, x, y):
    """Point (x, y) de la vidéo source -> position dans l'image de sortie (cadre, agrandissement, y45 ; zoom 1 seulement)."""
    sw, sh = dims_base(base)
    c = p.get('cadre') or BASES[base][1] or [0, 0, sw, sh]
    s = max(W / c[2], H / c[3])
    ox = (c[2] * s - W) / 2
    oy = (c[3] * s - H) * (float(p.get('y45', 0.5)) if F45 else 0.5)
    return (x - c[0]) * s - ox, (y - c[1]) * s - oy, s


def est_emoji(ch):
    return ord(ch) >= 0x2600 and ch not in '…'


def calque_bandeau(base, p, cfg):
    """Bandeau blanc (texte noir) posé exactement sur un bandeau d'origine fixe (ex. bandeau italien de Monera),
    quel que soit le recadrage du plan. cfg : {"texte", "rect_src": [x0, y0, x1, y1], "taille" (px dans la source)}."""
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    x0, y0, x1, y1 = cfg['rect_src']
    X0, Y0, s = vers_sortie(base, p, x0, y0)
    X1, Y1, _ = vers_sortie(base, p, x1, y1)
    m = 3
    d = ImageDraw.Draw(im)
    noir = cfg.get('style') == 'noir'   # (17/12) "style": "noir" -> fond noir opaque, texte blanc, mots en gras en jaune (comme les autres textes)
    d.rounded_rectangle((X0 - m, Y0 - m, X1 + m, Y1 + m), radius=int(cfg.get('rayon', 20) * s), fill=(12, 12, 12, 255) if noir else (255, 255, 255, 255))
    taille = int(round(float(cfg.get('taille', 29)) * s))
    f = police(taille)
    fe = ImageFont.truetype(EMOJI, 109)
    lignes = cfg['texte'].split('\n')
    hl = int(taille * 1.25)
    yt = (Y0 + Y1) / 2 - hl * len(lignes) / 2 - taille * 0.08
    for k, l in enumerate(lignes):
        l = l.replace('\ufe0f', '')
        larg = sum(taille * 1.05 if est_emoji(ch) else d.textlength(ch, font=f) for ch in l.replace('**', ''))
        l = l.replace('**', '\x01')
        x = (X0 + X1) / 2 - larg / 2
        y = yt + k * hl
        gras = False
        for ch in l:
            if ch == '\x01':
                gras = not gras
                continue
            if est_emoji(ch):
                e = Image.new('RGBA', (136, 128), (0, 0, 0, 0))
                ImageDraw.Draw(e).text((0, 0), ch, font=fe, embedded_color=True)
                bb = e.getbbox()
                if bb:
                    e = e.crop(bb)
                    t = int(taille * 0.95)
                    e = e.resize((max(1, int(e.width * t / e.height)), t), Image.LANCZOS)
                    im.alpha_composite(e, (int(x + taille * 0.05), int(y + taille * 0.12)))
                x += taille * 1.05
            else:
                d.text((x, y), ch, font=f, fill=(JAUNE if noir else (150, 22, 44)) if gras else ((255, 255, 255) if noir else (15, 15, 15)))
                x += d.textlength(ch, font=f)
    return im


def filtre_plan(base, p, duree_sortie):
    fichier, cadre, extra = BASES[base]
    fl = []
    if extra:
        fl.append(extra)
    if p.get('filtre'):
        fl.append(p['filtre'])
    c = p.get('cadre') or cadre
    if c:
        fl.append('crop=%d:%d:%d:%d' % (c[2], c[3], c[0], c[1]))
    z = float(p.get('zoom', 1.0))
    # y45 (plan) : en 4:5 seulement, hauteur du cadre gardé (0 = haut de l'image, 0.5 = milieu, 1 = bas)
    y45 = float(p.get('y45', 0.5)) if F45 else 0.5
    if abs(z - 1) > 1e-3:
        N = max(int(round(duree_sortie * FPS)), 1)
        fl.append('scale=%d:%d:flags=lanczos:force_original_aspect_ratio=increase' % (2 * W, 2 * H))
        fl.append('crop=%d:%d:(iw-%d)/2:(ih-%d)*%s' % (2 * W, 2 * H, 2 * W, 2 * H, y45))
        fl.append("zoompan=z='1+%f*on/%d':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=%dx%d:fps=%d" % (z - 1, N, W, H, FPS))
    else:
        fl.append('scale=%d:%d:flags=lanczos:force_original_aspect_ratio=increase' % (W, H))
        fl.append('crop=%d:%d:(iw-%d)/2:(ih-%d)*%s' % (W, H, W, H, y45))
    if not base.endswith('ia'):   # base déjà passée à l'IA de netteté (nom en ...ia) : pas de netteté en plus (halos)
        fl.append('unsharp=5:5:0.7:3:3:0')
    return fichier, fl


def allonger(p, besoin, i):
    """Plan trop court pour sa voix : repousse la fin dans la base, sinon ralentit (0,75 au plus lent)."""
    v = float(p.get('vitesse', 1.0))
    duree = (float(p['fin']) - float(p['debut'])) / v
    if besoin <= duree:
        return
    fichier = BASES[p['src']][0]
    dispo = duree_fichier(fichier) - 0.05
    if p.get('fin_max') is not None:   # (17/12) coupure de scène dans la base : ne jamais allonger au-delà, figer la dernière image à la place
        dispo = min(dispo, float(p['fin_max']))
    fin_voulue = float(p['debut']) + besoin * v
    if fin_voulue <= dispo:
        print('  plan %d allongé : fin %.2f -> %.2f (voix %.2f s)' % (i, float(p['fin']), fin_voulue, besoin))
        p['fin'] = round(fin_voulue, 3)
    else:
        p['fin'] = round(dispo, 3)
        v2 = max((dispo - float(p['debut'])) / besoin, min(0.75, v) if p.get('fin_max') is not None else 0.75)   # avec fin_max : garde un ralenti déjà choisi
        print('  plan %d allongé : fin %.2f, ralenti %.2f (voix %.2f s)' % (i, dispo, v2, besoin))
        p['vitesse'] = round(v2, 3)
        reste = besoin - (dispo - float(p['debut'])) / p['vitesse']
        if reste > 0.01:   # base trop courte même ralentie : dernière image figée (écran de fin)
            p['gel'] = round(reste, 3)
            print('  plan %d : dernière image figée %.2f s' % (i, reste))


def rendre_plan(p, sortie, calque_png, est_fin=False):
    base = p['src']
    if base not in BASES:
        sys.exit('base inconnue : %s (choix : %s)' % (base, ', '.join(BASES)))
    v = float(p.get('vitesse', 1.0))
    duree_src = float(p['fin']) - float(p['debut'])
    gel = float(p.get('gel', 0))
    duree = duree_src / v + gel
    fichier, fl = filtre_plan(base, p, duree)
    if not os.path.exists(fichier):
        sys.exit('base pas encore prête : ' + fichier)
    # vitesse appliquée avant le zoom pour que t soit le temps de sortie
    filtres = ['setpts=(PTS-STARTPTS)/%f' % v, 'fps=%d' % FPS] + (['tpad=stop_mode=clone:stop_duration=%.3f' % gel] if gel else []) + fl
    fc = '[0:v]' + ','.join(filtres) + '[b];[b][1:v]overlay=0:0,format=yuv420p[o]'
    cmd = ['ffmpeg', '-v', 'error', '-y', '-ss', str(p['debut']), '-t', '%.3f' % duree_src, '-i', fichier,
           '-loop', '1', '-i', calque_png, '-filter_complex', fc, '-map', '[o]', '-t', '%.3f' % duree,
           '-an', '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', sortie]
    subprocess.run(cmd, check=True)
    return duree


def main():
    plan = json.load(open([a for a in sys.argv[1:] if not a.startswith('--')][0]))
    nom = plan['nom'] + (('_3x4' if FMT == '34' else '_4x5') if F45 else '')
    out_dir = os.path.join(CH, 'rendu'); os.makedirs(out_dir, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix='monter_' + nom + '_')
    atexit.register(shutil.rmtree, tmp, True)   # (v17) dossier temporaire supprimé même si le montage s'arrête en route (--voix, PAS EN CACHE, erreur)
    morceaux_v, total = [], 0.0
    elems = list(plan['plans'])
    if plan.get('fin'):
        elems.append(dict(plan['fin'], _fin=True))
    voix_id = plan.get('voix_id', VOIX_DEFAUT)
    # voix_ctx : texte utilisé à la place de « voix » pour le contexte des AUTRES phrases (garde leur cache ; '' = ne compte pas)
    phrases = [p['voix_ctx'] if 'voix_ctx' in p else p.get('voix_contexte', p.get('voix', '')) for p in elems]
    k_acc = int(plan.get('accroche', 0))
    voix = {}
    for i, p in enumerate(elems):
        if p.get('voix'):
            d0 = k_acc if i >= k_acc else 0
            avant = ' '.join(x for x in phrases[d0:i] if x)
            if p.get('voix_avant_plus'):   # plan retiré juste avant : son texte reste dans le contexte (cache gardé)
                avant = (avant + ' ' + p['voix_avant_plus']) if avant else p['voix_avant_plus']
            avant = avant[-300:]
            apres = ' '.join(x for x in phrases[i + 1:] if x)[:300]
            wav, d = voix_tts(p['voix'], voix_id, avant, apres)
            voix[i] = (wav, d)
            n = max(int(p.get('voix_plans', 1)), 1)
            grp = elems[i:i + n]
            dg = sum((float(q['fin']) - float(q['debut'])) / float(q.get('vitesse', 1.0)) for q in grp)
            print('  voix %d (%d plan%s) : %.2f s pour %.2f s d\'images  [%s]' % (i, len(grp), 's' if len(grp) > 1 else '', d, dg, p['voix']))
            if '--voix' in sys.argv:
                continue
            q = grp[-1]
            dq = (float(q['fin']) - float(q['debut'])) / float(q.get('vitesse', 1.0))
            allonger(q, dq + max(d + 0.35 - dg, 0), i + len(grp) - 1)
    if '--voix' in sys.argv:
        print('voix seulement : %d caractères' % sum(len(elems[i]['voix']) for i in voix))
        return
    debuts = []
    for i, p in enumerate(elems):
        debuts.append(total)
        cal = os.path.join(tmp, 'c%02d.png' % i)
        if p.get('_fin'):
            im = calque_fin(p.get('lignes', []), p.get('bouton', ''), p.get('y_lignes', 760), p.get('site', ''), p.get('offre', ''), p.get('appel', ''), p.get('garanties', ''), p.get('appel_taille', 60))
        else:
            im = calque_texte(p.get('texte', ''), p.get('pos', 'haut'), int(p.get('taille', 76)), p.get('y'), fond_du_plan(plan, p))
        if plan.get('bandeau') and not p.get('sans_bandeau'):   # bandeau d'origine refait en français, sous les textes (assombri à la fin)
            cfg = dict(plan['bandeau'])
            if 'bandeau_texte' in p:   # bandeau qui change à chaque plan (sous-titres d'origine dans une boîte blanche fixe)
                cfg['texte'] = p['bandeau_texte']
            if cfg.get('texte'):
                im = Image.alpha_composite(calque_bandeau(p['src'], p, cfg), im)
        im.save(cal)
        s = os.path.join(tmp, 'p%02d.mp4' % i)
        total += rendre_plan(p, s, cal)
        morceaux_v.append(s)
    lst = os.path.join(tmp, 'l.txt')
    open(lst, 'w').write(''.join("file '%s'\n" % m for m in morceaux_v))
    video = os.path.join(tmp, 'v.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', video], check=True)
    mus = plan.get('musique', 'noel')
    final = os.path.join(out_dir, nom + '.mp4')
    entrees, fc, labels = [], [], []
    if mus in MUSIQUES and os.path.exists(MUSIQUES[mus]):
        fo = max(total - 1.2, 0)
        entrees += ['-i', MUSIQUES[mus]]
        fc.append('[0:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:%.3f,asetpts=PTS-STARTPTS,'
                  'afade=t=in:d=0.3,afade=t=out:st=%.3f:d=1.2,volume=%s[mus]' % (total, fo, '0.55' if voix else '1.0'))
    if voix:
        k0 = len(entrees) // 2
        vl = []
        for j, (i, (wav, d)) in enumerate(sorted(voix.items())):
            entrees += ['-i', wav]
            ms = int((debuts[i] + (0.08 if i == 0 else 0.15)) * 1000)
            fc.append('[%d:a]aformat=channel_layouts=stereo,adelay=%d|%d[v%d]' % (k0 + j, ms, ms, j))
            vl.append('[v%d]' % j)
        fc.append('%samix=inputs=%d:normalize=0:dropout_transition=0,apad,atrim=0:%.3f[voix]' % (''.join(vl), len(vl), total))
        if mus in MUSIQUES and os.path.exists(MUSIQUES[mus]):
            fc.append('[voix]asplit[voix1][cle]')
            fc.append('[mus][cle]sidechaincompress=threshold=0.02:ratio=6:attack=15:release=350[musd]')
            fc.append('[musd][voix1]amix=inputs=2:normalize=0:weights=1 1.6[mix]')
        else:
            fc.append('[voix]anull[mix]')
    elif entrees:
        fc.append('[mus]anull[mix]')
    if entrees:
        mix = os.path.join(tmp, 'mix.wav')
        subprocess.run(['ffmpeg', '-v', 'error', '-y'] + entrees + ['-filter_complex', ';'.join(fc), '-map', '[mix]',
                        '-ar', '48000', '-t', '%.3f' % total, mix], check=True)
        # niveau des réseaux : -14 LUFS (2 passes loudnorm)
        r = subprocess.run(['ffmpeg', '-hide_banner', '-i', mix, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json',
                            '-f', 'null', '-'], capture_output=True, text=True).stderr
        m = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
        ln = ('loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true'
              % (m['input_i'], m['input_tp'], m['input_lra'], m['input_thresh'], m['target_offset']))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-i', mix, '-af', ln + ',aresample=48000', '-map', '0:v', '-map', '1:a',
                        '-c:v', 'libx264', '-crf', '20', '-preset', 'slow', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', '-t', '%.3f' % total, final], check=True)
    else:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-c:v', 'libx264', '-crf', '20', '-preset', 'slow',
                        '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', final], check=True)
    if voix:
        print('voix off : %d phrases, %d caractères' % (len(voix), sum(len(elems[i]['voix']) for i in voix)))
    # planche de contrôle : une image toutes les 0,75 s
    pl = os.path.join(out_dir, nom + '_planche.jpg')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', final, '-vf', 'fps=4/3,scale=216:384,tile=10x4:padding=4:color=white',
                    '-frames:v', '1', pl], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print('OK %s  %.1f s  -> %s' % (nom, total, final))


if __name__ == '__main__':
    main()
