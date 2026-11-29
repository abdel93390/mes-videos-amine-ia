# Étiquette : mettre le produit de l'élève à la place du produit concurrent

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
