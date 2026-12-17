# Journal de l'effaceur

Une entrée par version : ce qui a changé, sur quelle vidéo c'est testé, ce qui reste à faire.

## v4 sur main (28/11/2026, MYB3 MyBeet → Betalia, 85 s)
Les versions v2 à v4 étaient restées sur la branche `claude/friendly-hawking-r73yjy` ; `main` avait encore la v1, qui efface tout le rectangle autour de chaque ligne : sur MYB3, l'élève a vu « beaucoup de flou, surtout aux sous-titres ». v4 (masque serré : lettres + contour + 5 px) mise sur `main`.
Essai MYB3 : v4 lancée en 1080 (après l'IA de netteté) avec `--bande 1440 1730` : 10 s en 4,3 min (25,8 fois la durée) ; décor autour des lettres net (os, cuve en inox), petit lissage là où une lettre cachait un détail (genou).
**À faire dans cet ordre :** IA de netteté → effaceur v4 en 1080 → étiquette du produit (`outils/etiquette/`), pour que l'effaceur ne repasse jamais sur l'étiquette.

## v4 (27/11/2026)
**Cas :** pub MyBeet 1, animation à la craie sur un tableau noir (3 min 11 s, 360x640). Les dessins à la craie sont blancs sur fond sombre, comme le texte.
**Changements :**
- Le filtre « texte sur du noir pur » regarde maintenant le vrai noir (< 20) au lieu de < 35. Sur le tableau (30 à 60), le contour sombre des sous-titres faisait écarter de vrais sous-titres (« Z wiekiem », « się niszczy »). Le carton noir de MyBeet 2 reste écarté.
- Une ligne de texte doit être au moins 1,8 fois plus large que haute : ça écarte des bouts de dessin.
- **Sur une vidéo dessinée (craie, tableau, croquis), toujours utiliser `--bande`** autour des sous-titres. Sans ça, des morceaux de dessin sont pris pour du texte. Ici : `--bande 425 495`.
**Test :** essai de 10 s, texte effacé sur 300 images sur 300, en 1,3 min (8 fois la durée). Les dessins à la craie restent intacts.

## v3 (27/11/2026)
**Changement :** masque **serré**. Au lieu d'effacer tout le rectangle autour du texte, l'effaceur n'efface plus que les lettres, leur contour et leur ombre (5 px autour du blanc). Le vrai décor entre les lettres et autour reste intact, et LaMa a beaucoup moins à inventer : **nettement moins de flou**. L'ancien mode reste disponible avec `--rectangles`.

**Test :** MyBeet 2, 10 premières secondes, comparé à la v2 en gros plan (zoom x2).
- Titre d'accroche sur la banane et la fenêtre : la texture (pluie sur la vitre, peau de la banane) est gardée, alors que la v2 lissait tout. Avec 4 px autour des lettres, il restait des petits points sombres (contour des lettres) ; à 5 px, il n'en reste presque plus.
- Bulles « To co? » et « Znowu późny trening? » : le tapis et les chaussons sont plus nets qu'en v2.
- Reste : quand le texte cache une partie d'un visage (le haut de la banane), LaMa invente des traits, parfois bizarres.
- Vitesse : 10,9 fois la durée de la vidéo.
- Vidéo entière (3 min 12 s) : 5752 images sur 5752, texte effacé sur 3509, en 16,9 min (5,3 fois la durée). Ensuite, `vmake.py --existant` accepte le résultat (même nombre d'images, 47 périodes de texte). Barbe, chemise et cœur bien refaits sur l'aperçu.

## v2 (27/11/2026)
**Changements :**
- Le texte est cherché **dans toute l'image**, plus seulement dans une bande : ça couvre les titres en haut et les bulles de dialogue placées près des personnages. `--bande` permet encore de limiter la recherche.
- Filtre plus strict : il faut au moins 3 lettres blanches séparées, et le texte posé sur du noir pur est ignoré (écran de montre « 72 BPM », carton noir « MIESIĄC PÓŹNIEJ » : la méthode les traite autrement).
- Chaque groupe de texte (titre, bulle, sous-titre) est effacé à part.
- Calculs d'image plus rapides avec OpenCV (une première version de la v2 prenait 54 fois la durée de la vidéo).

**Test :** pub MyBeet 2 en polonais, 3 min 12 s, 360x640, animation 3D, avec titre d'accroche en haut et bulles de dialogue un peu partout.
- Repérage sur une image toutes les 4 s : tous les sous-titres, bulles et titres trouvés, scènes de nuit comprises ; plus de faux repérages (montre, reflet sur une machine).
- Essai sur 10 s : texte effacé sur 262 images sur 300, en 2,3 min (13,9 fois la durée, à cause du titre et des bulles effacés en même temps). Visages et décor bien refaits ; léger flou par endroits.
- Pas traité (et c'est voulu) : la carte de fin en couleur (« 2+1 GRATIS » rouge, « Link poniżej » jaune), le carton noir. Ils restent à faire avec les patches de la méthode.

## v1 (27/11/2026)
**Contenu :** repérage du texte blanc pur collé à un contour sombre, dans la bande des sous-titres trouvée toute seule. Le masque de chaque image réunit celui des 2 images d'avant et d'après, pour attraper les fondus. Ensuite, LaMa (big-lama, Apache 2.0) efface seulement autour du texte, avec 40 px de contexte et une zone réduite à 480 px de large au plus.

**Test :** pub MyBeet en polonais, 85 s, 360x640, sous-titres blancs à contour, animation 3D.
- Essai sur 10 s : texte effacé sur 279 images sur 300, en 1,2 min (7,3 fois la durée). Décor bien refait (os, sol, escalier).
- Vidéo entière : 2562 images sur 2562, texte effacé sur 2435, en 10,2 min (7,2 fois la durée). Ensuite, `vmake.py --existant` de la méthode accepte le résultat : même nombre d'images, 13 périodes de texte toutes dans la bande des sous-titres (y 500-556). Petit flou par endroits sur les fonds détaillés.

**Comparé ce jour-là, et non retenu :**
- Replicate `hjunior29/video-text-remover` (environ 0,015 $) : taches floues visibles.
- Replicate ProPainter : propre, mais licence non commerciale, donc interdit pour les pubs.
- MiniMax-Remover : licence non commerciale.
- Flux optique fait maison : collages faux.
- `video-subtitle-remover` utilisé tel quel, sans carte graphique : mode STTN, 12 min pour 10 s et rien d'effacé ; mode LaMa, propre mais environ 35 fois la durée (sa détection du texte est lente).

**Reste à faire :**
- Moins de scintillement dans la zone effacée quand l'image bouge.
- Texte en couleur, texte sur rectangle, karaoké.
- Plus de vitesse : sauter les images presque identiques.

## Vérification de v1 sur une vidéo longue (28/11/2026, MB1470, 4 min 19, 3D réaliste, 360x640)
Vidéo entière : texte effacé sur 4 013 images sur 7 782 en 21 min (4,9 fois la durée). `verifier.py` (nouveau) : netteté de la zone effacée / décor = 1,05 en médiane, 0,86 pour les 5 % les plus bas ; pires à 0,6 (pull rouge à flocons, 0:16) invisibles à l'œil en gros plan ; aucun reste de lettre sur 3 765 images. Pas besoin du bandeau blanc sur cette vidéo.

## 29/11/2026 — MB1470 : « flous » sous les sous-titres vus par l'élève (v07)
- Cause 1 (2 %) : base de l'IA prise sur la vidéo effacée entière ; l'effaceur avait retouché 235 images sans sous-titre (pulls à motifs). Corrigé : image d'origine hors des boîtes de `detecter.py`.
- Cause 2 (98 %) : décor inventé sous le texte, lissé sur les motifs. Essai de 4 solutions sur 45-60 s (actuel / vrai décor + grain / bande sombre / bandeau blanc) : vrai décor choisi.
- `vrai_decor.py` : seuil de mouvement 4 (sur 255), preuve de non-mouvement exigée autour (poids > 0,25), portée ±90 images dans le plan.

## 02/12/2026 — Essai v4 en 1080 sur MYB3 (squelette 3D, 360x640, 85 s), 0:04 → 0:14
Demande de l'élève : « est-ce que tu peux supprimer les sous-titres ? » (aucune version sans sous-titres trouvée).
- Chaîne : IA de netteté en 1080 (`agrandir.py --debut 4 --duree 10`, 140 s pour 300 images), puis `effacer.sh --bande 1380 1770 --largeur-max 0` (texte effacé sur 288 images sur 300, 6,3 min, 38 fois la durée).
- Gros plans 1:1 : propre sur le décor flou (labo, vaisseau sanguin, fermeture éclair) ; une tache lissée sur la jambe du squelette derrière « sam zamienia » (0:08), là où un objet net passe sous les lettres.
- Vidéo entière estimée : environ 20 min (netteté) + 55 min (effaceur), 0 €.

## 02/12/2026 — v5 : lettres JAUNES du karaoké (`--jaune`), MYBEET 8 min 23 en HD 720x1280
- Pub MyBeet « escalier » : sous-titres karaoké polonais, mots blancs et mot dit en jaune, contour sombre. La v4 n'effaçait que le blanc : « Bo », « klatkę », « 41 » restaient en jaune.
- `--jaune` : une lettre compte aussi si elle est jaune vif (R > 200, V > 170, R-B > 90, V-B > 70) ; le masque serré prend aussi ses bords adoucis. Sans l'option, rien ne change (casques jaunes et gilets ailleurs dans l'image : on garde `--bande`).
- Test : `effacer.sh src_hd.mp4 clean_10s.mp4 --duree 10 --bande 840 1020 --jaune` : texte effacé sur 300 images sur 300 (226 avec la v4), 3,1 min pour 10 s en 720x1280 ; aperçu : plus aucun reste jaune.

## 02/12/2026 — `effacer_en_morceaux.sh` : vidéo longue en morceaux, 2 travailleurs (MYBEET 8 min 23, 720x1280)
- Un seul effaceur sur 4 cœurs : 48 images/min (66,6 min pour les 4 000 premières images), soit plus de 5 h pour 8 min 23 ; et une tâche de fond coupée à 2 h perd tout le morceau en cours.
- Deux effaceurs lancés côte à côte sans réglage : celui à 4 cœurs tombait à 1,8 images/min. Avec `--fils 2` chacun : 13 min par morceau de 1 000 images et par travailleur (environ 150 images/min à deux). Les 11 086 images restantes en 70 min.
- Morceau sans sous-titre (carte de fin, 15000-15085) : l'effaceur s'arrête sur « AUCUN sous-titre » ; les images sont reprises telles quelles dans le même format (crf 16, passage en RVB comme l'effaceur), sinon le collage sans recompression échoue.
- Raccords entre morceaux regardés (3999/4000, 9999/10000, 14999/15000) : invisibles. Décodage complet sans erreur.
- Test de l'outil rangé : 2 morceaux de 30 images avec sous-titres (texte effacé 30/30 et 30/30) et 2 sans sous-titre (repris tels quels), collés : 60 images sur 60.

## 16/12/2026 : effacer_en_morceaux.sh, collage final corrigé
Avec un dossier donné en chemin relatif (ex. `vm/n02/morceaux`), le collage final échouait (« Impossible to open vm/n02/morceaux/vm/n02/morceaux/clean_000000.mp4 ») : ffmpeg lit les chemins de liste.txt à partir du dossier de la liste. La liste ne contient plus que les noms des morceaux. Tous les morceaux étaient faits : le collage à la main avait donné les 975 images. Mesuré le même jour (Norra 1059212360522302, 720x1280, `--jaune --largeur-max 0`, morceaux de 250 images) : 12 à 13 min par morceau quand la machine est libre, 35 min quand 5 rendus tournent à côté.

## 16/12/2026 : deux limites vues sur Dodorado 2850379125358292 (720x1280, sous-titres blancs + émojis)
- Un mot blanc posé sur un fond très sombre (« cozy » sur un pantalon noir, images 185 à 204) n'a pas été vu : effacé ensuite avec outils/effacer-objets (rect, marge 4). Après l'effaceur, toujours balayer les plans utilisés à la recherche de lettres blanches restantes.
- Un objet caché sous les sous-titres (batterie sur une table) ressort déformé, avec un saut de forme d'une image à l'autre. Caméra fixe : la vraie bande de table a été recollée depuis une image du même plan sans sous-titre. Les émojis en couleur restent toujours : les effacer avec outils/effacer-objets.

## 16/12/2026 (soir) : contrôle image par image de la Dodorado livrée (l'élève voit « des flous, des traces »)
- **2 images oubliées** au début d'un sous-titre (images 926-927 de la base) : le texte anglais réapparaît en flash. Contrôler aussi la 1re et la dernière image de chaque sous-titre.
- **Faux positifs hors du texte** : des objets fins et contrastés ont été pris pour du texte, même sur des images sans sous-titre (branches d'arbre qui scintillent, boîte aux lettres écrasée en tache noire, prise USB blanche et anse de tasse, portant de vêtements derrière des têtes). Contrôler aussi les images SANS sous-titre et hors de la bande, et y remettre l'image d'origine.
- **Fond baveux sur un décor à motif** (tapis, 4 s) : le motif inventé saute à chaque changement de sous-titre. Caméra fixe : prendre le vrai tapis dans les images sans sous-titre du même plan (outils/fond-temporel ou fond-reel), LaMa seulement sur ce qui bouge.
- Un fond sombre de sous-titres trop étroit ou trop transparent (65 %) laisse voir environ 35 % de la zone refaite : le prévoir aussi large que l'ancien sous-titre et plus opaque.

## 17/12/2026 : ChoosePulse « thermostat » (pub 43, 720x1280, sous-titres blancs)
- Recomposition sans perte : image d'origine partout, image effacée seulement sur le masque de l'effaceur. Les fausses détections (bureau, pieds de chaise) sont retirées du masque : on y garde l'image d'origine.
- Contrôle chiffré avant le rendu : compter les pixels retouchés de chaque plan et vérifier qu'ils sont 100 % sous le fond noir arrondi des nouveaux sous-titres. Un pixel retouché hors du fond = une trace visible.
- Fond fixe sous les sous-titres de la fin (neige avec traces de pas) : vrai sol recalé depuis les images voisines, sinon les traces réapparaissent d'un coup quand le sous-titre change.
- Logo qui revient dans un plan (lave-linge) : effacer tant qu'il est net et arrêter le plan juste avant son retour, plutôt que d'effacer un logo en mouvement.
