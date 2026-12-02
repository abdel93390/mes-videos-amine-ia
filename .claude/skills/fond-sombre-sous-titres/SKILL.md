---
name: fond-sombre-sous-titres
description: Faire disparaître le flou autour des sous-titres d'une pub traduite DÉJÀ FINIE (sous-titres français incrustés, anciens sous-titres effacés qui laissent une zone baveuse), sans refaire la vidéo ni avoir le dossier de travail. Pose un fond sombre arrondi derrière chaque sous-titre en gardant exactement les mêmes mots au même moment. Utiliser quand l'élève dit « il reste du flou à côté des sous-titres », « enlève les flous », ou veut corriger une ancienne version livrée.
---

# Fond sombre derrière les sous-titres d'une vidéo déjà finie

Résultat validé par l'élève le 02/12/2026 sur FB1464 (« c'est parfait ») : sous-titres blancs nets sur un fond sombre arrondi (opacité 0,8), plus aucun flou visible autour.

## Ce qu'il faut
- La vidéo finie (1080x1920, sous-titres français incrustés, blancs).
- Idéalement la pub d'origine avec ses anciens sous-titres (même nombre d'images) : le fond couvrira aussi la zone où ils ont été effacés. Une vidéo de comparaison « ORIGINAL | NOTRE VERSION » convient : on prend sa moitié gauche avec `--origine-crop`.
- Python avec numpy, scipy, Pillow, et ffmpeg (déjà dans la session).
- Le script : `outils/rendu-1080/fond_sombre_fini.py` du dépôt `mes-videos-amine-ia` (version de référence, sur `main`). Si le dépôt n'est pas là, une copie est dans `scripts/` à côté de ce fichier.

## Étapes
1. Dire à l'élève, en une phrase, ce qui va être fait et le temps prévu (environ 4 à 5 min par minute de vidéo sur 4 cœurs), lire l'heure avec `date` (+1 h pour Paris) avant d'annoncer une heure.
2. **Extrait de 30 s d'abord**, vérifié puis envoyé dans la conversation :
   ```
   ffmpeg -i finie.mp4 -t 30 -c copy finie_30.mp4
   ffmpeg -i comparaison.mp4 -t 30 -c copy comp_30.mp4
   python3 outils/rendu-1080/fond_sombre_fini.py finie_30.mp4 extrait_30s.mp4 --origine comp_30.mp4 --origine-crop 540:960:0:0
   ```
   Regarder soi-même des images avant | après (dont un sous-titre sur 2 lignes et un moment sans sous-titre) AVANT d'envoyer. Envoyer l'extrait et une image avant/après, attendre son « ok ».
3. **Vidéo entière** en tâche de fond suivie (jamais avec `&`), un seul gros calcul à la fois :
   ```
   python3 outils/rendu-1080/fond_sombre_fini.py finie.mp4 sortie.mp4 --origine comparaison.mp4 --origine-crop 540:960:0:0
   ```
   Il écrit aussi `sortie_zones.json` : nombre de sous-titres trouvés, sous-titres laissés sans fond parce qu'ils sont posés sur le produit.
4. Son au niveau des réseaux, sans toucher à l'image : `bash outils/son/niveau.sh sortie.mp4 finale.mp4` (-14 LUFS).
5. **Contrôle automatique de toute la vidéo** (demandé par l'élève : le fond ne doit jamais disparaître puis réapparaître) :
   ```
   python3 outils/rendu-1080/controle_fond.py finie.mp4 finale.mp4 c.npy
   python3 outils/rendu-1080/controle_fond_trous.py c.npy 300
   ```
   Chaque ligne = un moment avec du texte blanc à contour noir mais sans fond : le regarder (image), corriger si c'est un sous-titre.
6. Vérifier toute la vidéo (une image toutes les quelques secondes, avant | après, zoom sur les sous-titres et le produit), puis l'envoyer DANS la conversation (pas de lien GitHub).

## Réglages
- `--opacite 0.8` (défaut, choisi par l'élève) ; `--bande 1180,1560` = zone des sous-titres en 1080x1920 ; `--crf 18` (une seule compression).
- `--fond-sur-produit` : fond serré autour du texte même quand le sous-titre est écrit sur le produit (choix de l'élève sur FB1464 le 02/12/2026 : il préfère un fond qui ne disparaît jamais).
- `--prolonge 0` (défaut) : ne pas laisser un vieux texte affiché après la voix.
- `--combler 0.5` : pour une vidéo dont les anciens sous-titres ont été effacés par l'IA (MYBEET) : entre deux phrases, le fond reste (vide) au lieu de clignoter. Pas sur un tableau à la craie (FB1464) : le fond vide cacherait le dessin.
- La cadence (24 ou 30 images/s) est lue dans la vidéo (v10) : vérifier quand même que la sortie a la même durée que la vidéo finie.
- `--apercu 2,26,150 --dossier-apercu dir` : images avant | après sans rendre la vidéo (lent : il lit toute la vidéo jusqu'au dernier instant demandé).

## Pièges déjà rencontrés (ne pas les refaire)
- Calcul de luminosité en int16 : débordement, aucun sous-titre trouvé. Toujours int32.
- Le tableau noir est presque aussi sombre que l'ombre des lettres : on reconnaît un sous-titre à son blanc pur dense, pas à son ombre.
- Sous-titres sur 2 lignes espacées de 25 px : il faut réunir les deux lignes, sinon une ligne passe grisée sous le fond.
- Un sous-titre posé sur le produit de l'élève (étiquette rose, gélules) est laissé sans fond, pour ne jamais cacher le produit. Le rose se reconnaît à b > g : la peau de la main (b < g) ne doit pas compter, sinon des sous-titres restent flous à tort.
- Le bâton de craie blanc dans la main ressemble à un sous-titre : un vrai sous-titre a au moins 5 lettres séparées.
- Le fond ne doit jamais monter sur le produit (flacon, gélules) : son haut reste sous la dernière ligne rose du produit (v6). Regarder les plans produit avant | après avant d'envoyer.
- Un objet blanc épais (craie, flacon blanc) n'est pas une lettre : il est écarté, sinon le sous-titre voisin n'est pas reconnu et le fond apparaît en cours de phrase (v6).
- Une main ou la craie qui touche la fin d'une phrase : la zone du texte doit rester symétrique autour du centre, sinon un mot passe sous le fond (« u » de « un an », v7). Regarder chaque moment où la main passe sur un sous-titre.
- Vérifier aussi qu'il n'y a pas de clignotement du fond entre deux phrases (trous de 1 à 4 images comblés, v7).
- Lire les lignes « laissés sans fond » de la sortie et regarder ces instants : s'il n'y a pas de produit à l'écran, c'est une erreur.
- Ne jamais envoyer un essai sans l'avoir regardé soi-même : l'élève veut « aucun raté ».
- Sous-titres karaoké avec le mot dit en couleur (MB1470 : rose 216,27,96, jaune 255,212,0 sur les photos) : v12 les garde au-dessus du fond. Autre couleur : `--couleurs-mots "r,g,b;r,g,b"`. Le rose d'un mot n'est pas le produit (produit = zone rose ÉPAISSE, b - g > 30).
- Pulls rouges de Noël : pas le produit (b - g < 20, `--rose-bg`). Flocons blancs collés aux lettres : écartés, une lettre a son contour noir (règle gardée seulement si les lettres ont un vrai contour noir ; ancien style à ombre floue = tout le blanc compte).
- Quand la fiche de la vidéo existe (textes `karaoke` de `rendu.textes`), comparer les images avec sous-titre et les images avec fond sur toute la vidéo : aucun sous-titre sans fond hors des photos du produit.
- Cadence supposée à 24 images/s (avant v10) : sur une vidéo en 30 i/s, la sortie dure plus longtemps et se décale du son.
- Police grasse (MYBEET) : le croisement du « t » était pris pour de la craie et sa barre passait sous le fond. Zoomer à 100 % sur un « t » avant d'envoyer.
- Fond collé à une photo rose du produit (MB1470, `--fond-sur-produit`) : zoomer à 100 % autour des lettres BLANCHES. Avant la v14, le fond rose vu entre une lettre blanche et son contour noir restait en petites taches roses ; et le fond serré remontait sur le bandeau blanc d'offre posé au-dessus.
- Un mot karaoké seul à l'écran (« ans. », et « Betalia. », « C. » en jaune sur une photo rose) n'était pas reconnu avant la v14/v15 : vérifier les phrases d'un seul mot, surtout sur les photos du produit.

## Encore mieux, si possible
Une version de la pub d'origine SANS sous-titres (bibliothèque Meta) donne le vrai zéro flou sans fond. La demander d'abord à l'élève ; le fond sombre est la solution quand on ne l'a pas.
