# Étiquette : mettre le produit de l'élève à la place du produit concurrent

## v3 (29/11/2026) — À UTILISER pour un pot tenu en main ou posé : `pots_v3.py`
L'élève a trouvé la v1/v2 « très mal faite » : étiquette rose fluo à côté d'une scène aux couleurs douces, étiquette étirée, bord de l'ancienne étiquette visible, **doigts recouverts** (« ça se voit que tu la tiens pas bien »). La v3 corrige tout ça :
- le pot est **repéré sur chaque image** (tache rose de l'étiquette d'origine sur la vidéo 360, morceaux réunis, rectangle lissé dans le temps) : l'étiquette couvre toute la largeur du pot, sans deviner les coins à la main ;
- **proportions justes** : sur la photo, prendre l'étiquette ENTIÈRE, du haut du rose jusqu'au bas de la bande blanche (« 60 gélules »), pas seulement le rose (sinon étirée de 1,5 fois) ;
- **couleur et ombre de la scène** : rose de l'élève ramené au rose d'origine (Lab, moyenne et écart), lumière lente du pot d'origine reprise, blanc ramené au blanc d'origine ; **même douceur** que la vidéo (photo réduite avant d'être posée) ;
- **doigts devant** : tout ce qui est beige (os : vert > bleu, alors que le rose et les lettres rosées ont vert ≤ bleu) reste l'image d'origine ;
- **arrondi du pot** : le bord haut de l'étiquette d'origine est ajusté par une parabole, et l'étiquette de l'élève est courbée d'autant ; elle est **coupée au contour du pot d'origine** (pas de coin qui dépasse) ; autour des doigts, le rose/rouge d'origine est remplacé mais l'os reste ;
- lettres d'origine jaunies par l'IA de netteté : elles ressemblent à l'os ; les doigts sont donc ouverts (traits fins enlevés) avant d'être gardés ;
- **netteté réglée toute seule** (29/11/2026, l'élève voyait « plein de flous » sur la boîte) : sur l'image du milieu de chaque plan, `calibrer()` essaie plusieurs douceurs (et une accentuation) et garde celle dont la netteté (variance du laplacien) égale l'étiquette d'origine de la base IA. Sur MYB3, le gros plan à 63 s était 4 fois moins net que l'original avec la douceur fixe 0,45. Bords du masque moins flous (1,0 px). Pots en rose uni : plus de grain près des anciennes lettres (on les devinait) ;
- **réglage par plan** : `tex_quad` / `tex_bas` dans un plan remplacent ceux du haut. Pot penché dont la bande blanche d'origine reste visible sous l'étiquette (MYB3, 68 s) : `tex_quad` = partie rose seule de la photo et `tex_bas` plus bas, la bande blanche de l'élève couvre alors celle d'origine. Pour refaire un seul plan sans tout relancer : `pots_v3.py` sur ce plan seul, puis `outils/rendu-1080/remplacer_images.py` pour recopier ses images dans la vidéo ;
- **photo préparée** : sous le pot, la photo de la fiche a souvent des gélules posées ; refaire le bas du pot en blanc (copie d'une ligne blanche juste sous l'étiquette) avant de s'en servir (`photo1_pot.png` sur MYB3), et `tex_bas` un peu sous l'étiquette pour couvrir les pictogrammes d'origine ;
- modes : `un` (un pot, morceaux réunis), `plusieurs` (une tache = un pot, la fermeture éclair fine est écartée), `cles` (un pot, coins relevés sur 2 ou 3 images clés et interpolés : pot qui s'approche, zone qui toucherait la fermeture éclair), `fixe` (coins donnés au début et à la fin du plan, interpolés : pots qui se chevauchent, le pot de devant en dernier).
```bash
~/.cache/voix-gratuite/sep/bin/python outils/etiquette/pots_v3.py reglages.json suivi360.mp4 base1080.mp4 sortie.mp4 --apercu dossier   # début/milieu/fin de chaque plan, original | nouveau
~/.cache/voix-gratuite/sep/bin/python outils/etiquette/pots_v3.py reglages.json suivi360.mp4 base1080.mp4 sortie.mp4
```
Exemple : `exemple_MYB3_pots_v3.json` (10 plans). Toujours regarder les aperçus en grand, à côté de l'original, avant de lancer toute la vidéo : couleur, bords, doigts, restes de lettres ou de pictogrammes.
Ensuite `etiquette.py` pour le reste (pots qui tournent en rose uni, logo, boutons). Ordre : IA de netteté → effaceur v4 → `pots_v3.py` → `etiquette.py`.

## Flacon posé à plat, plans fixes (tableau à la craie, FB1464, 29/11/2026) : `etiquette_complete.py`
L'élève a vu qu'en bas de l'étiquette restaient « 60 kapsułek » et les 2 pictogrammes du concurrent : l'ancienne étiquette ne couvrait que le rose. Cet outil pose l'étiquette **entière** de sa photo (rose + bande blanche « 60 gélules », « 100 % Végane ») sur la vidéo 1080 finie (avant les sous-titres), plan par plan, avec les rectangles 720 de `craie_flacon_etiquette.json` (x 1,5).
- rangées mesurées sur la vidéo : haut du rose = haut du rect + 0,022 h, fin du rose = + 0,983 h ; la bande blanche suit, **tassée à 0,85** (plus courte sur le flacon d'origine), le bas du flacon reste visible ;
- couleurs : gain du rose et gain du blanc pris sur la vidéo, ombre du cylindre par colonnes ;
- main, manche et tableau gardés, mais **seulement les grandes taches** (150 px et plus) : sinon des pixels des anciennes lettres pris pour de la peau laissent des points blancs dans le texte ;
- **fondus entre deux plans** : quand un plan entre en fondu, le flacon d'origine apparaît en transparence 2 ou 3 images AVANT que l'étiquette soit posée (rose trop pâle pour être repéré). FB1464 : « MyBeet » visible à 2:56 (images 4238-4240), vu seulement en regardant le début et la fin de chaque plan. Après la pose, vérifier les images juste avant chaque plan ; `fondu_flacon.py --avant N --apres M --zone x0,y0,x1,y1` refait le fondu avec l'image propre (a mesuré sur chaque image).
- sortie sans perte ; ensuite `rendu_karaoke.py` sur cette base. Tester d'abord : `--test 3930,4150,4300,4900 --dossier D` (original | nouveau).
```bash
python3 outils/etiquette/etiquette_complete.py base_finale.mp4 base_etiquette.mp4 --photo photo_produit.webp --config craie_flacon_etiquette.json
```

## Ancienne méthode (v1-v2, `etiquette.py`, mode par défaut « coller ») : ne plus l'utiliser pour les gros plans

Remplace l'étiquette d'un pot concurrent (ex. MyBeet) par celle de l'élève (ex. Betalia), **directement sur le pot que tient le personnage**, image par image, en suivant ses mouvements. Gratuit : tout tourne sur la machine de la session (0 €, 0 crédit).
Il sait aussi effacer les lettres d'un pot qui tourne trop vite, et changer le texte d'un bouton (« Kup teraz » → « Commander »).

## Comment ça marche
- **Coller** (mode par défaut) : on donne les 4 coins de la partie rose de l'étiquette sur une image du plan. L'outil suit le pot dans tout le plan (points suivis + homographie), colle l'étiquette prise sur la photo de la fiche produit, reprend l'éclairage du pot d'origine (ombre du cylindre) et laisse les doigts devant.
- **Effacer** (`"mode": "effacer"`) : pour un pot qui tourne ou se voit de biais (on ne peut pas y coller une étiquette plate). La surface rose de l'étiquette est refaite unie (lissée à partir du rose seul, avec l'ombre du pot) : plus de lettres ni de logo, et pas de taches. `"lisse": false` revient à l'ancien mode (lettres bouchées une à une, laissait des taches : l'élève les a vues).
- **Auto** (`"mode": "auto"`, pour les petits pots) : sur chaque image, trouve tout seul les étiquettes roses (tache rose en forme d'étiquette), les suit d'une image à l'autre et y colle l'étiquette de l'élève. Ne garde que les pots vus dans au moins la moitié des images du plan (`presence_min`), bouche les trous et tient la position au début/à la fin du plan (`tenir`, 10 images) : pas de clignotement. Réglages : `zone`, `aire_min` (30), `aire_max` (3000), `saut_max` (25). Ne l'utiliser que sur un plan entier où le pot est trouvé du début à la fin (sinon l'étiquette changerait au milieu du plan) : pas sur les pots qui dansent ou trop petits.
- **Logo** (`"mode": "logo"`, `"logo": logo.png`, `ref`, `quad`) : pose seulement le logo blanc de l'élève (découpé sur sa photo : le blanc devient le logo) sur un pot qui tourne déjà passé en rose uni, à la place du logo concurrent, en suivant le pot (même suivi que le collage). Le `quad` suit le sens du texte : haut du logo vers le bouchon. Testé sur le 1er plan de MYB3 (pot couché qui verse les gélules, puis redressé).
- **Bouton** (`"mode": "bouton"`) : efface le texte clair d'un bouton et écrit le nouveau texte au même endroit, à la même largeur, avec la même luminosité (suit le bouton qui clignote ou s'éteint).

## Utilisation
```bash
bash /home/user/mes-videos-amine-ia/outils/etiquette/etiquette.sh <config.json> <suivi.mp4> <entree.mp4:sortie.mp4> [<entree2.mp4:sortie2.mp4>]
```
- `suivi.mp4` : la vidéo d'origine **sans sous-titres** (`clean_vmake.mp4` de l'effaceur), à sa taille d'origine (ex. 360x640). C'est sur elle qu'on suit le pot.
- `entree:sortie` : les vidéos à modifier, de préférence **déjà agrandies en 1080x1920** (règle de l'élève) : l'étiquette est alors collée en 1080, nette. Traiter `src.mp4` et `clean_vmake.mp4` avec la même config.
- Exemple complet : `exemple_MYB3.json` (pub MyBeet → Betalia, 85 s, 8 plans collés, 5 plans effacés, 3 boutons).

## La config
```json
{"texture": "photo_fiche.png", "tex_quad": [[202,398],[698,398],[698,882],[202,882]], "tex_bas": 1060, "fps": "30",
 "plans": [
  {"images": [1750, 1799], "ref": 1775, "quad": [[178,432],[296,430],[293,555],[180,556]]},
  {"images": [2170, 2217], "ref": 2193, "quad": [[214,447],[256,447],[256,492],[214,492]], "clip": [[200,420],[254,420],[254,520],[200,520]]},
  {"mode": "effacer", "images": [0, 43], "zone": [0, 0, 240, 320]},
  {"mode": "bouton", "images": [2356, 2401], "zone": [212,314,302,343], "centre": [256,328], "largeur": 80, "texte": "Commander"}
 ]}
```
- `texture` : photo de la fiche produit de l'élève (pot de face). `tex_quad` : coins de la partie rose de l'étiquette sur cette photo (haut-gauche, haut-droite, bas-droite, bas-gauche) ; `tex_bas` : bas de ce qu'on colle (bande blanche du bas comprise).
- `quad` : les 4 coins de la partie rose de l'étiquette d'origine, sur l'image `ref` de la vidéo de suivi (coordonnées de la vidéo de suivi). Pour les relever : une image agrandie avec une grille (voir `zoom.py` plus bas).
- `clip` : polygone hors duquel on ne colle pas (pot caché en partie par un autre pot).
- `effacer` : `zone` = rectangle où chercher l'étiquette ; `lettre` (7) = taille des lettres à boucher.
- `bouton` : `zone` = rectangle du texte d'origine (sans le bord lumineux du bouton), `centre` et `largeur` du nouveau texte.

## Relever les coins
Une image agrandie avec une grille, pour lire les coordonnées :
`~/.cache/voix-gratuite/sep/bin/python /home/user/mes-videos-amine-ia/outils/etiquette/zoom.py travail/<REF>/src.mp4 <image> <x0> <y0> <largeur> <hauteur> zoom.png`

## Vérifier
Toujours regarder le résultat sur chaque plan (une image au début, au milieu et à la fin du plan), en gros plan : bords de l'étiquette, doigts, lettres d'origine qui restent. Les tout petits pots, où l'on ne lit rien, peuvent rester (le signaler à l'élève).

## Limites (version 1)
- Le pot doit garder la même face vers la caméra pendant le plan (sinon : mode `effacer`).
- Étiquette collée à plat : pas de courbure du cylindre. Ça ne se voit pas sur les plans courts.
- Couleurs pensées pour une étiquette rose sur un pot blanc (MyBeet/Betalia). Pour une autre couleur, régler la détection du rose dans `etiquette.py` (`rose`, `t_rose`, `s_rose`).

## Origine et licences
Écrit pour ce dépôt. Utilise OpenCV (Apache 2.0), NumPy, Pillow : usage commercial autorisé.
L'historique est dans [JOURNAL.md](JOURNAL.md).

## Effacer un nom ou logo de marque sur une boîte
Voir `effacer_marque/LISEZMOI.md` (17/12/2026, boîte « CozyKind » de la vidéo 7 du châle).
