# Effaceur gratuit de sous-titres

Efface les sous-titres incrustés d'une vidéo, à la place de Vmake, sans crédit et sans service payant : tout tourne sur la machine de la session.

## Comment il marche
1. Il trouve la bande où se trouvent les sous-titres, puis, image par image, le texte blanc entouré d'un contour sombre.
2. Il redessine le décor caché derrière le texte avec **LaMa**, un modèle d'intelligence artificielle libre (licence Apache 2.0, usage commercial autorisé). Il ne travaille que la zone autour du texte : le reste de l'image n'est pas touché.
3. La vidéo de sortie a exactement les mêmes images, la même cadence et le même son que l'entrée.

## Version 4 (masque serré)
N'efface que les lettres, leur contour et leur ombre (5 px autour), pas tout le rectangle : beaucoup moins de flou. Texte cherché dans toute l'image (`--bande Y0 Y1` pour se limiter à la bande des sous-titres, conseillé). Ancien mode : `--rectangles`.
Sur une petite source (360x640) : faire d'abord l'IA de netteté (`outils/ia-nettete/`), puis lancer l'effaceur sur la vidéo 1080 (bande ×3), puis l'étiquette du produit.

## Utilisation
```bash
bash outils/effaceur/effacer.sh entree.mp4 sortie.mp4 --apercu avant_apres.jpg
```
Options : `--jaune` (prend aussi les mots JAUNES des sous-titres karaoké, v5), `--duree 10` (essai sur les 10 premières secondes), `--bande Y0 Y1` (bande des sous-titres en pixels, si elle est mal trouvée), `--masque masque.mp4` (montre le texte repéré), `--largeur-max 0` (qualité maximale, plus lent).
Le premier appel de la session installe les outils dans `~/.cache/effaceur` (quelques minutes).

## Limites (version 1)
- Seulement les sous-titres **blancs à contour sombre** : pas encore le texte en couleur, sur rectangle ou en karaoké.
- Lent : environ 8 fois la durée de la vidéo (une vidéo de 8 min prend environ 1 h).
- Léger scintillement là où était le texte quand l'image bouge (les nouveaux sous-titres le cachent en grande partie).

## Origine et licences
- Modèle LaMa : https://github.com/advimman/lama (Apache 2.0).
- Fichier du modèle téléchargé depuis le projet https://github.com/YaoFANGUK/video-subtitle-remover (Apache 2.0).
- Le reste (repérage du texte, assemblage) a été écrit pour ce dépôt.

L'historique des versions et des tests est dans [JOURNAL.md](JOURNAL.md).

## Vérifier qu'il n'y a ni flou ni reste de lettre (demande de l'élève)
`python3 /home/user/mes-videos-amine-ia/outils/effaceur/verifier.py travail/<REF>/src.mp4 travail/<REF>/clean_vmake.mp4 --bande Y0 Y1`
Donne la netteté de la zone effacée par rapport au décor autour (1 = aussi net) et les pires images, puis le nombre d'images avec des restes de lettres. Regarder les pires en gros plan (original | effacé | final) et montrer l'image à l'élève.

## Vrai décor sous les sous-titres effacés (`vrai_decor.py`) — à faire AVANT l'IA de netteté
L'effaceur invente le décor sous le texte : sur un fond à motifs (pull, veste, nœud) ça se voit en « zone lissée », surtout après l'IA de netteté, qui rend tout le reste très net. Il se trompe aussi parfois hors des sous-titres (pull à sapins retouché sans aucun texte sur MB1470).
1. Repérer les vrais sous-titres : `python3 outils/bandeau-blanc/detecter.py travail/<REF>` → `st_boites.json`.
2. `python3 outils/effaceur/vrai_decor.py travail/<REF>/src.mp4 travail/<REF>/clean_vmake.mp4 travail/<REF>/analyse.json <dossier_sortie> --images A-B --boites travail/<REF>/st_boites.json --bande 380,530` (par tranches de 500 images : environ 2 min chacune en 360x640).
   - Hors des vrais sous-titres : l'image d'origine (l'effaceur s'y est trompé).
   - Dans les sous-titres : chaque pixel reprend le vrai pixel d'une image voisine du même plan (±90 images) où il n'y a pas de texte ET où rien ne bouge autour ; sinon on garde l'effaceur.
3. Base de l'IA : la vidéo effacée avec ces corrections (voir `exemple_recoller_1080_MB1470.py` : seules les images qui changent repassent dans l'IA, puis sont recollées dans la base 1080 avec un bord adouci ; du grain fin est ajouté là où l'effaceur reste, pour qu'il ne paraisse plus lissé).
Sur MB1470 (essai 45-60 s) : col et sapins du pull de la fillette rendus intacts, motif de la manche du papi retrouvé ; 26 % des pixels de texte repris du vrai décor (plans où les personnes bougent : le reste garde l'effaceur + grain).

## Vidéo longue (plus de 2 min) : `effacer_en_morceaux.sh`, deux fois plus vite
Lancer DEUX fois la même commande en même temps, chacune en tâche de fond suivie (délai 2 h) ; relancer si des morceaux restent :
```bash
bash outils/effaceur/effacer_en_morceaux.sh travail/<REF>/src.mp4 travail/<REF>/effaceur --bande 840 1020 --jaune
```
Morceaux de 1 000 images, 2 cœurs par travailleur, reprise automatique ; à la fin : `travail/<REF>/effaceur/clean.mp4`.
Sur 8 min 23 en 720x1280 : environ 13 min par morceau et par travailleur (au lieu de plus de 5 h avec un seul effaceur).
