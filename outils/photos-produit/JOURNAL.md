# Journal des photos produit

## v1 — 27-28/11/2026 (MYBEET → Betalia, velyzio.com)
- Flacon MyBeet (14126-14668, 8 min) remplacé par les photos Betalia : img1 (flacon sur fond rose) recadrée avec zoom lent, img4 (« Soutien de la circulation ») entière sur fond flou, badge « 2+1 OFFERTE ».
- Plans « verser les gélules » (12142-12210) : aller-retour sur les images de la main sans flacon.
- Recadrages : cx 0,285 évite la colonne d'icônes à droite de img1 ; zoom 1,22 → 1,14 coupait « BETTERAVE » : 1,22 au plus avec cx 0,31.
- La fiche du produit a changé le script : Betalia n'est pas « pressé à froid » mais « obtenu à basse température » (photo comparative img3), 1100 mg par jour.
- Le CDN Shopify a répondu « local_rate_limited » une fois : nouvel essai après quelques secondes (dans recuperer.py).
- Outils rangés ici le 28/11.

## Étiquette du petit flacon suivie image par image (28/11/2026, MB1470, pub MyBeet → Betalia)
Flacon MyBeet posé sur une table de 4:05 à 4:13 pendant que le narrateur parle (étiquette illisible mais présente). `etiquette_flacon.py` : corps du flacon Betalia (photo1) posé sur le flacon d'origine, suivi par `cv2.matchTemplate` (score 0,93 à 0,98 une fois posé, 0,6 à 0,8 pendant que la main le pose), couleurs ramenées à la lumière de la pièce, flou de bougé, doigts gardés. Résultat jugé naturel (lumière et douceur raccord).
Pièges vus : avant que le flacon soit dans la zone de recherche (tenu en main plus haut), le suivi collait l'étiquette sur le canapé ; et la dernière image de la plage était déjà la coupe du plan suivant (étiquette collée sur la cheminée). Solutions : photo du plan précédent prolongée de 0,7 s sur les images « en main », plage arrêtée 1 image avant la coupe.

## v2 — 29/11/2026 : étiquette remplacée sur le flacon tenu à la main
- Demande de l'élève : « lui, il montre l'objet avec sa main et toi, tu mets juste la photo, pourquoi ? ». Essai sur MYBEET 14230-14309 (2,7 s, flacon tendu vers la caméra qui s'approche) : 78 à 1 244 points suivis par image, étiquette Betalia bien collée, doigts gardés.
- Réglages : étiquette d'origine 150,530,905,1640 sur l'image 14270 (base 1080 IA) ; étiquette de la photo img1 205,400,688,1035 ; sous-titres polonais 1370-1470 ignorés pour le suivi.
- Premier rendu trop « collé » (rose de la photo plus vif que la scène) : couleur ramenée au rose de l'étiquette d'origine, proportionnellement à la saturation (le blanc reste blanc), plus ombres de la scène (luminance floue, exposant 0,6).
- Proportions différentes (MyBeet plus haute que Betalia) : l'étiquette est un peu étirée en hauteur, peu visible.
- Outil testé depuis le dépôt sur le même plan (source 360 agrandie par l'IA).
- v2.1 (29/11) : l'élève a vu que la fin du plan « n'allait pas du tout » : quand le flacon recule et tourne, l'étiquette plate débordait du flacon (effet carte collée). Corrigé : la nouvelle étiquette est découpée selon la silhouette de l'ancienne (rose + son bas blanc, prolongé sur la largeur du flacon), et seuls les morceaux de peau venant de l'extérieur sont gardés par-dessus (les petits logos rouges de MyBeet étaient pris pour des doigts et réapparaissaient en taches).

## v3 — 29/11/2026 : étiquette « fondue » dans le flacon (`etiquette_en_main.py`)
- Retour de l'élève sur la v2.1 : « à la fin, on a l'impression que tu as rajouté une étiquette sur l'étiquette d'origine ». Vu en gros plan : bords droits de la photo, coin qui dépasse sur l'épaule du flacon, liseré de l'ancienne étiquette visible à gauche, rose plus vif que la scène.
- Corrigé (essai MYBEET 14230-14309) :
  - forme = enveloppe du rose de l'ancienne étiquette + son bas blanc + son liseré (petits morceaux roses et rouge foncé collés au bord), et la photo, prolongée en rose uni au-delà de ses bords, remplit exactement cette forme ;
  - le rose de l'étiquette se reconnaît à « peu de vert, plus de bleu que de vert » (la peau, même dans l'ombre, a l'inverse ; l'ancien test prenait le rose sombre pour des doigts) ;
  - lumière : éclairage de la photo retiré, éclairage de l'ancienne étiquette (rose et blanc séparément) appliqué ;
  - couleur : chaque pixel est un mélange blanc/rose, on change le blanc et le rose et on garde le mélange (un gain par couleur rendait le texte blanc vert-bleu) ; couleurs de la photo mesurées sur l'étiquette seule, pas sur ses marges ;
  - flou réglé sur la netteté du texte de l'ancienne étiquette, réglages lissés sur 5 images ;
  - courbure : écarts des points suivis au modèle plat, lissés en un champ de correction.
- Marges de la photo : d'abord recopiées en miroir (texte « AVE » répété au bord), puis prolongées (rayures) ; bon réglage : couleur moyenne du bord, lissée le long du bord.
- Retour suivant : « encore très loin du résultat du concurrent ». Cause : toute la vidéo est passée par la petite définition (360) puis par l'IA de netteté ; notre étiquette, nette comme une photo, ne l'était pas. `--meme-ia` : étiquette posée sur l'image 360 d'origine, puis le tout repassé dans la même IA (Real-ESRGAN général) ; seule la zone de l'étiquette est reprise. Même grain et mêmes lettres « peintes » que le concurrent ; le très petit texte (« Complément alimentaire », « végan ») devient aussi flou que le sien.
- Erreur rangée : la v2 avait pris le nom `etiquette_flacon.py`, déjà utilisé par l'outil du petit flacon posé (MB1470), et l'avait écrasé. Outil MB1470 remis à l'identique, le mien renommé `etiquette_en_main.py`. Toujours vérifier qu'un nom n'existe pas avant de créer un outil (`ls outils/*/`).
- v3.1 (29/11, « tu peux encore améliorer jusqu'au même résultat que le concurrent ») : comparaison à taille réelle, image par image :
  - étiquette étirée de 10 % en hauteur : le rectangle d'origine descendait au fond du flacon (1640) au lieu du vrai bas de l'étiquette (1555) ; repères corrigés des deux côtés (photo : bords du corps 203-694, étiquette 385-1027 ; vidéo : 145,527,900,1555 sur l'image 14270). Proportions identiques au concurrent, le bas arrondi du flacon reste l'original ;
  - liseré clair sur le bord gauche : halo du fond rose de la photo sur ses 10 premiers pixels → remplacé par la couleur du bord ;
  - « goutte » sombre en haut : là où l'ancienne étiquette n'a pas de repère de lumière, valeur fixe à bords francs → lumière à deux échelles ;
  - traces du texte et des icônes rouges de MyBeet dans la lumière (lignes, ombre grise sous « 100 % végan ») → lumière mesurée sur le rose et sur le blanc épais seulement, motifs écartés (écart > 20 % à la lumière locale) ;
  - tremblement de l'étiquette d'une image à l'autre (3,6 px en moyenne, jusqu'à 15 px à la fin) : la pub est une animation 3D au mouvement fluide → coins lissés sur 7 images (polynôme d'ordre 2, pondéré par les points suivis) et champ de courbure moyenné sur 5 images.

## 29/11/2026 — étiquette du flacon « mal ancrée » (MYBEET 1435027404874910, plan de fin 5:25-5:33)
L'élève : « lui, quand il pose sa boîte, ça ne bouge pas, c'est ancré ; toi tu l'as mal fait ».
- Cause : position de l'étiquette repérée image par image sur le rose d'origine : sauts de 15 à 35 px quand les doigts touchent
  l'étiquette (la peau se mêle au rose), tremblement de 1 à 2 px ensuite.
- Correction (`exemples/flacon_ancre_MYBEET.py`) :
  1. flacon posé : médiane glissante (sauts retirés) puis lissage large (Savitzky-Golay 31 images) — l'étiquette ne bouge plus que
     avec le zoom de la caméra ;
  2. flacon dans la main : se caler sur le BAS du rose (jamais caché par les doigts, qui tiennent par le haut) et sa largeur dans le
     tiers bas, hauteur = rapport mesuré sur le flacon posé ; peau retirée du masque ; flou de bougé comme l'image (0,5 × déplacement) ;
  3. images refaites en 720, passées à l'IA à part, insérées avec `finir_karaoke.py --inserer` (zone sans couleurs gérée).
- À vérifier toujours : planche « original | nous » image par image sur le passage où la main pose le produit.

## 29/11/2026 (suite) — « regarde la différence » : étiquette plate comme un autocollant
Capture de l'élève (5:33, concurrent | nous) : chez le concurrent l'étiquette fait le tour du flacon rond ; la nôtre était un rectangle plat.
- Mesure sur le vrai flacon : haut de l'étiquette plus bas au milieu qu'aux bords de 3 % de la largeur (caméra un peu au-dessus) ;
  bords de l'étiquette plus clairs (reflets).
- Correction (`exemples/flacon_ancre_MYBEET.py`, `flacon_fixe`) : étiquette ENROULÉE sur un cylindre (colonnes en arcsin, demi-angle 65° :
  texte resserré sur les côtés), haut et bas courbés (3 % en haut, 4,5 % en bas), côtés assombris (0,8 + 0,2 cos θ), reflets du rose
  d'origine colonne par colonne, 3,5 % plus large pour couvrir tout le rose d'origine (sinon couture rouge/magenta sur les bords),
  photo rognée de 8 px (liseré sombre), flacon coupé par le bord de l'image géré (copie élargie).
- À faire pour toute étiquette remplacée sur un objet rond : jamais un rectangle plat collé.

## v4 — 29/11/2026 : étiquette FABRIQUÉE (`fabriquer_etiquette.py`) au lieu d'un morceau de photo
- Retour de l'élève : « sa photo (du concurrent), il n'y a aucun flou de A à Z, l'étiquette est bien faite et bien fabriquée. Notre problème, on n'arrive pas à fabriquer correctement l'étiquette ».
- Cause : la « photo » collée est déjà une prise de vue (lumière, arrondi, petite définition, gélule devant le bas) ; repassée par l'IA (`--meme-ia`), le petit texte devient flou.
- Solution : 1) dérouler l'étiquette de la photo (cylindre : x = centre + rayon × sin(angle)) ; 2) mesurer chaque élément (boîtes des textes mot par mot, pastille, panneau aux coins arrondis de 90, ronds « 60 » et badge, cercles décoratifs) ; 3) la redessiner à plat en grand (Poppins Bold ajustée exactement à chaque boîte, « Complément alimentaire » amincie, logos feuille repris de la photo par seuil puis lissés) ; 4) l'enrouler comme sur un flacon ; 5) `etiquette_en_main.py --propre`, sans `--meme-ia`.
- Réglages ajoutés à `etiquette_en_main.py` : netteté réglable dans les deux sens (l'IA de la vidéo rend les bords très francs : masque de netteté si besoin), lumière du panneau blanc prise sur le blanc seul et très douce (les icônes de l'ancienne étiquette faisaient des taches grises).
- Résultat sur MYBEET 14230-14309 : lettres nettes du début à la fin, y compris quand le flacon recule ; plan de l'étiquette rangé dans `exemple_betalia.json`.

- 29/11/2026 (3e capture de l'élève) : le bas de l'étiquette restait presque droit. Les bords d'une étiquette sur un flacon rond vus d'un peu
  au-dessus sont des ELLIPSES (y = b·√(1−x²), coins qui remontent vite), pas des paraboles ; b mesuré sur le vrai flacon : 6-8 % de la
  largeur en haut de l'étiquette, environ 12 % en bas (plus on descend, plus l'ellipse s'ouvre).
- 29/11/2026 (4e retour de l'élève) : « tu es censé prendre le flacon, effacer les informations du concurrent et mettre les miennes ».
  Nouvelle méthode `etiquette-reelle/` (voir son LISEZMOI) : le vrai flacon garde sa forme et sa lumière ; c'est la méthode par défaut
  désormais pour un flacon concurrent bien visible.

## v5 — 29/11/2026 : garder l'étiquette du CONCURRENT, n'effacer que ses informations (mode `--zones`)
- Demande de l'élève : « normalement tu es censé prendre le flacon, effacer les informations du concurrent et mettre les miennes… pourquoi on invente la roue ? ».
- Méthode : `fabriquer_etiquette.py derouler` sur l'image où le flacon est de face (MYBEET 14270, corps 145-900, étiquette 527-1555, k=2, 85°) ;
  plan avec « fond_image » + « effacer » (logo, titres : boîte entière remplie de rose ; texte de pastille, « kapsulek », icônes : blanc ;
  sous-titre incrusté : bande blanche aux bords fondus, sa fin sur le rose ; rond « 60 » redessiné) + textes de l'élève aux mêmes tailles et
  couleurs (prises sur l'étiquette) ; `exemple_mybeet_vers_betalia.py` écrit ce plan. `dessiner` sort aussi `_zones.png` (ce qui change).
- Pose : `etiquette_en_main.py --zones zones_enroulee.png` : seules ces zones sont remplacées, le reste de l'étiquette reste l'original image par image.
  Lumière des zones = rapport « vidéo / image de référence » couleur par couleur, pris sur le rose autour pour le rose et sur le blanc épais pour
  le blanc (le rapport du rose appliqué au blanc donnait des reflets colorés) ; sans ça, rectangles visibles autour des zones.
- Pièges : une boîte « clair » laisse l'ombre des anciennes lettres (bords anti-crénelés) → effacer la boîte entière ; remplir le blanc
  avec du blanc peu coloré seulement (sinon voile rose) et une couleur moyenne loin de tout repère (sinon zone noire) ; zones prolongées
  au bord de l'étiquette (bas des icônes).
- L'élève propose aussi de faire refaire l'étiquette à plat par ChatGPT (image `ETIQUETTE_A_PLAT_concurrent.png` donnée, sans le sous-titre) :
  l'image qu'il rapportera sera recalée sur l'étiquette déroulée puis posée avec le même mode `--zones`.

## v6 — 29/11/2026 : l'étiquette refaite par ChatGPT, posée nette dans la main, puis mise dans la vidéo finale
- L'élève a fait refaire par ChatGPT une photo du flacon Betalia dans la disposition du concurrent (image nette, « 100 % Végane »).
  Posée avec `etiquette_en_main.py` comme une photo : `--photo flacon_chatgpt.png --coins-photo 231,458,849,1222` (bords du corps, haut du rose,
  bas du panneau blanc) et `--net` : jamais de flou ajouté (l'élève : « la personne qui regarde voit un produit flou, elle n'a pas confiance »),
  étiquette arrêtée à son bord du bas (avant : bande floue et icônes du concurrent sous le panneau), bas de la photo prolongé net.
- Pièges : la limite du bas dilatée avec une ancre en haut REMONTE le masque (icônes visibles) ; l'étendre à tout le cadre fait déborder
  sur les côtés quand le flacon tourne → seulement le bas, sur la largeur de l'étiquette.
- Mise dans la vidéo finale : `outils/rendu-1080/remplacer_plan.py` (seul le morceau entre 2 images clés est réencodé, 215 images ;
  le reste recopié tel quel, écart 0,00) → MYBEET_FR_9x16_v02.mp4, envoyée à l'élève avec un extrait de 10 s.


## 29/11/2026 — MYB3 : 14 plans animés par Higgsfield (Kling 3.0 Omni Frames, 3,75 crédits le plan)
- 52,5 crédits pour 14 plans de 3 s. Contrôle en gros plan : 9 propres sur la partie utilisée ; défauts sur 5 (pot levé vers la caméra : texte déformé ; 2 pots en saut : texte illisible ; pot contre la joue : petit texte déformé ; 2 pots qui basculent : texte déformé après 0,6 s ; badge « 100 % Végane » devenu vert dès 0,1 s).
- Plan 68 s (Kie, déjà livré en v10) : petit texte déformé aussi → `coller_etiquette.py` avec l'image ChatGPT : suivi corrélation 0,92-0,98, texte net sur les 44 images, pas de raccord visible.
- `coller_etiquette.py` essayé sur le badge vert (pot qui bouge et grossit) : étiquette dédoublée ; sur le pot contre la joue (zone penchée) : suivi perdu (corrélation -1). Gardés en image fixe.
- Pot posé immobile sur le canapé : zone de l'image ChatGPT collée (recalée par corrélation de phase) → texte stable.

## 01/12/2026 — FB1464 v08 : toute l'étiquette du pot refaite (0 crédit)
- Défauts trouvés dans la v07 livrée : bas de l'étiquette resté MyBeet (texte polonais « kapsułek », pastille drapeau polonais) ; étiquette collée qui glisse sur le pot (texte coupé à droite en fin de vidéo) ; fondu 4238-4244 avec l'ancien pot MyBeet en transparence ; sous-titres doublés sur le pot (4013-4084).
- Le pot MyBeet est plus haut que celui de Betalia (étiquette 1,405 au lieu de 1,31) : étiquette fabriquée plus haute, lettres non étirées.
- Repérage : couleur rose ; 8 plans fixes (pot et caméra immobiles, coupes franches) + entrée en glissant (3917-3938) + 1 fondu.
- Essais ratés corrigés : flou de mouvement ajouté à l'entrée (l'original est net, rendu « brouillé ») ; détection de peau à l'entrée (prenait l'ombre des sous-titres : ancienne étiquette visible) ; fondu corrigé par différence (l'ancien pot MyBeet restait) -> image du fondu refaite avec les deux pots propres.
- Main qui passe devant le pot (3944-3962) : l'écart avec le pot « propre » faisait réapparaître l'ancienne étiquette (la v07 la perdait sous la main). Main repérée à sa couleur en YCrCb (peau FB1464 : Cr 154-158, Cb 109-111 ; étiquette : Cb >= 120), morceaux < 400 px retirés, bords doux ; fin de la glissade (3939-3941) traitée comme pot en mouvement. Livrée en v08.

## 01/12/2026 — MYBEET 1435027404874910 : fin animée par Kling + flacon de la cuisine (Higgsfield de l'élève, 11,5 crédits annoncés)
- Prix réels Higgsfield (estimate_video_cost) : kling_o3_flf pro sans son = 1,25 crédit/s (8 s = 10 crédits, 4 s = 5) ; gpt_image_2_6
  (moteur de ChatGPT) = 0,75 crédit en qualité « low » 1k (sortie 752x1344 seulement), 1 crédit « medium », 2 crédits « high » 2k.
- Fin : photo de l'élève agrandie en 9:16 par gpt_image_2_6 (scène réussie mais basse définition) → flacon NET de la photo d'origine
  recollé dessus (repère = étiquette rose, `exemples/kling_depart_photo_nette.py`), bande du haut assombrie en dégradé ; Kling 8 s,
  image de début = image de fin, consigne « bottle perfectly still… only leaf shadows and breeze » : étiquette identique et nette sur
  les 193 images (contrôle toutes les 24 images en gros plan). Passé à 30 i/s (minterpolate), pastilles (`textes-ecran/plan_fin_kling.py`).
- Cuisine (flacon posé, personnages qui bougent) : PAS de Kling (il aurait recréé les visages et les mains). L'image refaite par
  gpt_image_2_6 avait le bon flacon mais les petits textes faux (« Chmplément alirnentaire ») : on n'en garde rien. À la place,
  la VRAIE boîte de la photo (texte exact), aux proportions de la photo (le flacon de la vidéo est plus allongé : ne jamais étirer
  l'étiquette), calée image par image sur l'étiquette rose du flacon de la vidéo (centre, largeur ×1,10, bas), lumière prise sur le
  blanc du bouchon de la vidéo, ce qui dépasse de l'ancien flacon effacé avec LaMa (`exemples/boite_reelle_sur_plan.py`).

## 02/12/2026 — MB1470 en HD (720x1280 agrandi en 1080) : pot MyBeet remplacé par Betalia, plan par plan
- `allonger_etiquette.py` (nouveau) : la photo Betalia a une étiquette plus courte (hauteur/largeur 1,25) que MyBeet (1,40). On rallonge
  SANS étirer les lettres : seules des bandes unies (rose, blanc du panneau) grandissent ; `--fixe` garde la pastille « 100 % Végane »
  entière (elle descend d'un bloc). v1 (rangées répétées) laissait des bandes visibles.
- `etiquette_en_main.py` : `--coins-ref` à 8 valeurs (pot penché), `--forme coins` (le rose sous une lumière chaude n'était trouvé
  qu'à moitié), `--courbure haut,bas` (bas arrondi : sinon coins carrés qui dépassent du pot), `--devant` (ruban gardé devant),
  `--net-flou 1.1` (pot flou de mouvement : étiquette floue aussi, sinon elle « saute »), `--segment` ; Sobel en float32 (OpenCV 5).
- `teinte_etiquette.py` (nouveau) : l'étiquette refaite prend le rose de l'étiquette d'origine (clarté, teinte, saturation en Lab,
  lissés dans le temps), le blanc des lettres reste blanc. Sur un petit pot doux, l'étiquette Betalia nette et plus foncée faisait
  « collée » (critique de l'élève sur la v10) : avec le flou mesuré (sans `--net`) + ce rose, elle se fond dans l'image.
- `avant_apres.py` (nouveau) : image AVANT | APRÈS de quelques images d'un plan, à envoyer à l'élève avant le rendu.
- `reetiqueter_pot.py` : `--segment` ; trous du masque rebouchés (texte pâle de l'ancienne étiquette) ; `masque` par plan
  (« aucun » quand la main est partie).
- Recette du plan (ex. pot tenu devant lui, 1080) : `etiquette_en_main.py base.mp4 seg.mp4 --images a-b --ref k --coins-ref <8 valeurs>
  --courbure 0.01,0.06 --photo betalia_r140.png --coins-photo 220,805,850,1687 --chroma 1.0 --forme coins --segment`, puis
  `teinte_etiquette.py base_du_plan.mp4 seg.mp4 seg_teinte.mp4`, puis `avant_apres.py`.

## 03/12/2026 — MB1470 HD, pot posé sur la table (plan D, 8 s) : étiquette moins « collée »
- `reetiqueter_pot.py` : nouvelles options de `plans.json` → `"arrondi_bas": 0.07` (coins du bas remontés de 7 % de la hauteur,
  étiquette tassée en douceur vers les bords : le bas suit l'arrondi du pot, plus de coins carrés) et `"bord_doux": 1.0` (bords de
  l'étiquette aussi doux que l'image, pas de découpe nette). Avec `"douceur": 1.6` (au lieu de 0.9) le texte a le même flou que le
  pot d'origine (petit pot dans une image douce, 1080 agrandi par l'IA). Contrôle : gros plan x2 AVANT | v1 | corrigé, image 100.


## 03/12/2026 — MB1470 HD, papi de profil (2:57, 3 s) : pot Betalia en main refait par Higgsfield (13,5 crédits, validé par l'élève)
- Entrée : le plan pris dans la base 1080 (sous-titres effacés, bouche française, netteté IA), coupé à 90 images = 3,0 s
  (`select='between(n\,a\,b)',setpts=N/30/TB`), + photo du pot Betalia (image du plan photo de la v10, bord blanc coupé).
- Higgsfield `kling4_0`, `mode` "video-edit", 1080p, 9:16, 3 s, `video_references` = le plan, `image_references` = photo :
  13,5 crédits, prêt en environ 1 min 30. Consigne : remplacer SEULEMENT le flacon, garder le ruban rouge, même taille, angle,
  flou et lumière, tout le reste identique image par image (pas de zoom ni de recadrage), aucun texte ajouté. Résultat :
  « Betalia » et « EXTRAIT DE BETTERAVE » lisibles, ruban gardé, gestes et visage identiques, cadrage identique (ECC : échelle
  1,000 ± 0,004, décalage < 3 px). L'élève : « c'est parfait ».
- Envoi : jsDelivr refuse dès que le dépôt dépasse 50 Mo au commit visé (403 « Package size exceeded », cas d'une branche de
  livraison avec des vidéos). Ce qui marche ici : `media_upload` puis `curl -X PUT` vers upload.higgsfield.ai (200), puis
  `media_confirm`. Résultat téléchargé depuis d8j0ntlcm91z4.cloudfront.net.
- Sortie Higgsfield : 24 i/s (73 images), un peu plus sombre (1,5 à 2 niveaux). `hf_integrer.py` (nouveau) : couleurs recalées
  par une droite a + b.x par canal, mesurée pixel à pixel hors du produit (la correspondance d'histogrammes faisait monter le
  vert des zones claires : 192 → 205, refusée), puis passage à 30 i/s par flux optique (DIS), sans doublon ni fondu ; sortie
  sans perte (qp 0, yuv444p), recollée avec `--remplacer seg:image_de_début` comme les autres plans.
  `python3 hf_integrer.py plan_entree_30ips.mp4 hf_24ips.mp4 seg.mp4 <nb images> --masque_bas <y du haut du produit>`


## 03/12/2026 — MYBEET HD : boîte du concurrent refaite par Kie GPT Image 2 (`kie_remplacer.py`, `images_ia_sur_plans.py`)
- L'élève : « les gélules, tu arrives à les faire ; c'est quand il y a la boîte que tu n'y arrives pas » (les plans boîte étaient
  remplacés par des photos Betalia en plein écran). Il a choisi 8 images sur la planche des 16 moments où on voit la boîte.
- GPT Image 2 image vers image sur Kie (2K, 9:16) : 8 images lancées ensemble, prêtes en environ 2 min, 80 crédits (9464,4 → 9384,4).
  Scène, homme, main, décor et cadrage recopiés ; étiquette Betalia juste sur les 8 images, même petite (« EXTRAIT DE BETTERAVE »,
  « FER | VITAMINE C », « Complément alimentaire », « 60 gélules », « 100 % végan ») ; sous-titres et badge « 2+1 GRATIS » retirés.
- Montage : plan 7:51 (7,2 s, la caméra avance jusqu'au gros plan sur l'étiquette puis recule) refait avec 5 images, zooms lents
  et fondus de 8 images ; 8:04 une image ; 8:06 deux images (zoom 1 → 1,5 puis fondu) + badge « 2+1 OFFERTE ». 30 s de calcul.
- Plan 7:58 ajouté à la demande de l'élève (« entre 7 et 10 s on n'a pas le produit comme sur le concurrent ») : 2 images de plus.
  Homme debout : juste du premier coup. Gros plan où il verse les gélules (flacon couché) : étiquette fausse 2 fois
  (« DEXTRAIT BETTERAVE », « alimetaire »), presque juste avec la photo du flacon TOURNÉE dans le même sens que dans la scène
  (`flacon_betalia_couche.jpg`) : seul « DE BBETERAVE » restait. Demander à Kie de corriger ce seul mot : pire (nouvelles fautes),
  10 crédits perdus. Mot corrigé à la main, gratuit (`exemples/MYBEET_HD/corriger_betterave.py`). Total Kie : 120 crédits (12 images).
- Règle : flacon couché ou penché -> donner la photo du produit tournée comme dans la scène ; ne jamais demander à l'IA de
  corriger un mot sur sa propre image, corriger soi-même. Exemples complets : `exemples/MYBEET_HD/` (taches_kie.json, montage.json).

## 03/12/2026 — MYBEET HD : plans boîte ANIMÉS avec Kling 4.0 (`kie_taches.py`, `retemps.py`)
- L'élève a refusé la v2 (images fixes avec zoom lent) : « il y a des moments où c'est pas animé ». Essai sur le plan 7:51 (7,2 s).
- Kling 4.0 images clés sur Kie, 6 s en 720p, les 5 images Kie validées (première, 3 clés, dernière) : 171 crédits, environ 4 min.
  L'homme bouge, la caméra avance jusqu'au gros plan puis recule ; étiquette Betalia juste et stable pendant tout le mouvement
  (Kling 3.0 la brouillait dès que le flacon bougeait, 60,6 crédits les 3 s).
- `retemps.py` : 144 images à 24 i/s -> 215 images à 30 i/s (vitesse 0,84, invisible), puis IA de netteté 1080 (2 min).
  Erreur corrigée : sens du flux optique inversé dans la 1re version (images qui tremblaient) ; même calcul que `hf_integrer.py`.
- Adresses publiques : jsDelivr refuse (dépôt > 50 Mo au commit) ; raw.githubusercontent.com/<compte>/<dépôt>/<sha>/<chemin> marche.
- Suite (même jour, accord de l'élève pour environ 440 crédits) : 5 plans de plus animés, tous justes du premier coup.
  - 6:44 (la main qui verse 2 gélules, 1,3 s) : nouvelle image GPT Image 2 du flacon penché (photo du produit TOURNÉE de 65° comme
    dans la scène, `flacon_betalia_644.jpg`), 10 crédits ; grands mots justes, petite pastille « Compléentalimertaire » réécrite à la
    main (`exemples/MYBEET_HD/corriger_pastille.py`, gratuit). Puis Kling : première ET dernière image = vraies images de la vidéo
    (main vide, paume avec 2 gélules), image Kie au milieu (@keyframe_1) : raccords parfaits avec les plans voisins (écart moyen 5/255).
  - 7:58 debout (1,6 s) : seulement @first_frame (l'image Kie), le reste décrit dans la consigne ; 7:58 gros plan (0,8 s) : première
    image Kie, dernière = vraie image suivante (paume sans flacon) ; 8:04 : première = vraie table vide, dernière = image Kie (une main
    entre et pose le flacon) ; 8:06 : deux images Kie (la caméra avance sur les 3 flacons) + badge « 2+1 OFFERTE » posé par-dessus.
  - Chaque plan Kling : 3 s en 720p = 85,5 crédits (le minimum, même pour un plan de 0,8 s) ; 5 plans + 1 image = 437,5 crédits,
    environ 4 min sur Kie (lancés ensemble). Étiquettes vérifiées en gros plan, image par image : « Betalia », « EXTRAIT DE BETTERAVE »,
    « FER | VITAMINE C » stables ; « DE BETTERAVE » un peu serré pendant que le flacon verse (0,4 s), accepté.
  - Calage : tout le plan de 3 s ramené à la durée du plan (`retemps.py`) : x1,1 à x3 plus vite, naturel car le geste d'origine
    est rapide ; puis IA de netteté (environ 0,5 s par image). Montage des clips : `exemples/MYBEET_HD/composer_plans_animes.sh`.
  - Règle : pour un plan animé qui se raccorde à la vidéo, donner à Kling la vraie image d'avant et/ou d'après comme première ou
    dernière image : le plan commence et finit exactement comme la vidéo, sans saut.

## 03/12/2026 — MB1470 plans 3:48 et 4:04 : pot refait par Kie (Kling 3.0 Omni « transformation »), recollé seul (`pot_ia_integrer.py`)
- Demande de l'élève : « à partir de 3:48 le produit bouge, c'est flou » (étiquette collée v13 sur une source très douce).
- Kie Kling 4.0 « reference-to-video » (1080p) : refusé, la bouche ne suit plus la voix française, « Betalio », petits textes faux ;
  facturé entrée + sortie (153 crédits pour 3 s).
- Kie `kling-3.0-omni/transformation`, mode « vidéo seule » + `elements` (un « sujet » @betalia = photo du pot + gros plan de
  l'étiquette), `aspect_ratio: auto`, 1080p : visage, lèvres, mains et cadrage gardés (écart < 1 px), pot net et naturel ;
  « Betalia » juste mais les petits textes restent déformés (« DEEBETTERAVE »). Facturé 30,2 crédits par seconde de SORTIE
  seulement (3 s = 90,6). Plan de 16,6 s coupé à sa coupe (max 15,5 s par appel). 3 appels en même temps, environ 6 min.
- La vidéo rendue est en 24 i/s, en avance d'environ 0,06 s, et parfois plus courte que l'entrée (7,71 s pour 7,90 s).
- `pot_ia_integrer.py` : avance et vitesse mesurées seules, couleurs calées hors du pot, 24 -> 30 i/s par flux optique,
  et SEUL le pot (forme du pot rose ancien + nouveau, `--rose`) est pris dans la vidéo IA : visage, lèvres françaises et
  netteté IA de notre version restent. Images non couvertes par l'IA : pot IA suivi avec le mouvement de notre image.
  Piège : le masque « ce qui a changé » seul ne prenait que le bas du pot quand les deux pots se ressemblent -> `--rose`.
- Puis la vraie étiquette est posée sur le pot de Kie avec `etiquette_en_main.py --net --forme coins` : texte exact, pot net.
  Le faire sur un cadre réduit autour du pot (environ 600x650) : sur l'image 1080x1920 entière, 260 images dépassent 28 min.
- Résultats v14 : pots C et D nets, étiquette exacte ; hors du cadre réduit rien ne change (écart 0) ; tremblement de
  l'étiquette environ moitié de v13 (médiane 0,1 à 0,65 px contre 0,93).
- Début du plan 4:04 (7326-7347, 0,7 s : le pot descend vite de la poitrine à la table) : oublié par le premier découpage
  (pot sans étiquette puis étiquette qui « apparaît » à 7348). Refait par Higgsfield kling4_0 « video-edit » 3 s 1080p
  (13,5 crédits) + `pot_ia_integrer.py --rose` ; le suivi d'`etiquette_en_main` décroche (pot flou qui tourne) :
  nouveau `coins_rose.py` (coins mesurés sur le rose du pot, lissés) + `etiquette_en_main.py --coins-images` (+ `--net-flou 1.1`
  pour garder le flou de mouvement). Raccord à 7348 : même taille d'étiquette (proportions passées de 1,12 à 1,31 sur
  12 images) et flou de l'étiquette suivante qui diminue sur 5 images (1,8 -> 0,3) jusqu'à l'arrêt du pot.
  Réglages : `coins_rose.py planD0_compo.mp4 coins.json --images 0-27 --zone 100,950,650,1700 --origine 140,960 --flou 9-13
  --proportions 0:1.12,12:1.12,21:1.31,27:1.31`, puis `etiquette_en_main.py crop.mp4 ... --ref 0 --coins-ref <coins image 0>
  --coins-images coins.json --net --net-flou 1.1 --forme coins --segment`. 20 s pour 28 images.
- À retenir : avant de lancer l'IA, regarder le plan ENTIER image par image (début et fin du mouvement compris).

## 03/12/2026 — MYBEET HD, plan de fin (une main pose le flacon, puis zoom) refait par Kie : GPT Image 2 puis Kling 4.0 (248 crédits)
- Méthode demandée par l'élève (« l'autre agent m'a gaspillé 1000 crédits ») : d'abord les IMAGES, validées par lui, ensuite seulement l'animation.
  1. `kie_taches.py` + `gpt-image-2-image-to-image` (9:16, 2K) : image 1 = l'image du plan, image 2 = photo du flacon Betalia.
     2 images (flacon posé, k=75 ; gros plan, k=238) : 2 x 10 crédits, justes du premier coup (« c'est parfait »).
  2. `kling-4.0/keyframe-to-video` 8 s 720p : `first_frame_url` = vraie 1re image du plan (table vide), `keyframe_urls` = [image k=75],
     `last_frame_url` = image k=238. 228 crédits (28,5 par seconde), environ 5 min, bon du premier coup : main naturelle,
     flacon posé debout, étiquette exacte et stable pendant tout le zoom. Consignes : `exemples/MYBEET_HD/fin_kling/taches_*.json`.
- 1re image propre (les textes polonais de la source dessus) : LaMa de l'effaceur (`~/.cache/effaceur/env/bin/python`,
  `torch.jit.load('/root/.cache/effaceur/big-lama.pt')`, cadre multiple de 8, bord fondu). Ratés avant : `cv2.inpaint` (ombre des
  lettres + tache) ; recoller la zone de l'image Kie alignée par ECC (double contour : parallaxe).
- Sortie Kling : 193 images à 24 i/s -> `retemps.py ... 239 --taille 720x1280` -> `agrandir_rapide.py --int8 --sans-perte` (125 s).
- Textes de la v05 remis SANS les refaire (`exemples/MYBEET_HD/fin_kling/calques_fin.py` puis `habiller_fin.py`) :
  - Badges fixes (« 2+1 OFFERTE », « GARANTIE 90 JOURS », « Lien ci-dessous ») : calque couleur + transparence tiré de la v05,
    sur les images où le fond bouge (zoom) : transparence = 1 - écart-type du pixel / écart-type du fond voisin ; couleur des bords
    = (médiane - (1 - a) x fond moyen) / a. Le contour sombre et l'ombre sont gardés. Ils apparaissent aux mêmes images que la v05.
  - Sous-titres : fond sombre mesuré sur la v05 (rangées et colonnes toujours sombres autour des mots de `karaoke_plan.json`),
    refait sur le nouveau décor (arrondi 28, noir 12, opacité 0,8) ; lettres (blanc + mot rose du karaoké) recopiées de la v05,
    élargies de 6 px pour le contour noir. Vérifié : le fond reste sous le flacon pendant le zoom (environ 20 px d'écart à la fin).
- Défauts de la v05 vus en passant (absents du nouveau plan) : 1 image de texte polonais juste avant chaque badge
  (9766, 9781, 9796 : « 90 DNI GWARANCJI », « link poniżej ») ; fonds vides 9750-9754, 9785-9789, 9840, 9893.
  Ici, un trou de 7 images au plus entre deux sous-titres garde le texte précédent (ni fond vide ni clignotement).
- Piège : `-shortest` avec le son de la v05 coupe une image (238 au lieu de 239) : `-af apad -t <durée exacte>`.
- À retenir : pour un plan Kie qui remplace un plan d'une vidéo finie, garder les textes de la finie en calques plutôt que
  de les redessiner (même police, même place, même minutage, à coup sûr).
- Remis dans la vidéo entière (v07) avec `outils/rendu-1080/remplacer_plan.py v05.mp4 plan.mp4 9750 v07.mp4` : seul le morceau
  depuis l'image clé d'avant (9647) est réencodé, 1 min 40 ; 9 992 images, son identique (même md5), écart 0,35 au plus hors du plan.
  Les 3 images de fond vide juste avant la coupe (9750-9752) : lettres du sous-titre précédent recopiées dessus, le plan
  « sans perte » commence donc à 9750. Comparatif « CONCURRENT | AVANT | APRÈS » refait avec `comparer.sh` (4 min).

## 03/12/2026 — MYBEET HD, plan cuisine de 3:55 (flacon posé, flou) : 1 image GPT Image 2 + flacon collé sur le vrai plan (10 crédits)
- Plan de 1,8 s (images 7012-7065), dont 0,6 s de fondu depuis le noir, léger panoramique (environ 25 px), flacon immobile.
  J'avais d'abord proposé Kling (3 s minimum = 85,5 crédits, personnages redessinés). L'élève, quand je lui ai proposé le
  collage : « il fallait faire ça dès le départ ». Règle : produit posé et immobile -> image GPT Image 2 + collage, pas d'IA vidéo.
- Image : `kie_remplacer.py`, image 1 = image de la BASE sans sous-titres (`base_ia_full`, flacon MyBeet net), image 2 = photo
  du flacon Betalia. 10 crédits, scène recopiée, étiquette exacte. Consigne : `exemples/MYBEET_HD/cuisine_355/`.
- Collage (`exemples/MYBEET_HD/cuisine_355/coller_flacon_gpt.py`) : image GPT calée sur la vraie image par ECC affine (hors
  flacons, corrélation 0,998) ; masque = là où les deux images diffèrent fort autour des flacons (ancien + nouveau, trous bouchés,
  +5 px, bord fondu) ; couleurs calées dans un anneau autour ; pour chaque image : mouvement ECC affine (images trop sombres
  du fondu : 1re mesure), moyenne glissante sur 5 images (écart 0,15 px en moyenne au flacon), gain par couleur pour le fondu.
- Pièges : (1) `findTransformECC(ref, image_n)` donne W tel que image_n(W x) = ref(x) : pour poser la réf sur l'image n,
  `warpAffine(ref, W)` SANS `WARP_INVERSE_MAP` (avec : le flacon part à l'opposé du panoramique, double flacon). (2) Un extrait
  fait avec `select` garde ses horodatages : décodé en brut, ffmpeg remplit depuis 0 s (24 Go, disque plein, mémoire tuée).
  Toujours `select=...,setpts=N/30/TB -r 30 -an`, et `-fps_mode passthrough` au décodage.
- Remis dans la vidéo (v08) avec `remplacer_plan.py ... 7012` : seul 7000-7065 réencodé.

## 03/12/2026 — MB1470 HD, pot posé sur la table (4:06-4:13) : 1 image GPT Image 2 + pot collé sur le vrai plan (10 crédits)
- Demande de l'élève (exemple MYBEET 3:55) : refaire le pot par ChatGPT et le coller, sans IA vidéo. Image du plan 7476 (base sans
  sous-titres) + `flacon_betalia.jpg`, `kie_remplacer.py` : 10 crédits, pot très naturel (bouchon strié, plastique brillant).
- GPT a écrit « Complément olimentaire » : `exemples/MB1470_HD/table_406/corriger_pastille.py` remet la pastille de la vraie photo,
  couleurs calées (blanc et rose de la pastille GPT). Toujours relire chaque mot de l'étiquette GPT en gros plan.
- Collage (`coller_pot_table.py`) : masque = GrabCut de l'ancien pot ∪ du nouveau (le masque « là où les images diffèrent » prenait
  la couverture et la table) ; nouveau pot ramené à la taille de l'ancien (×0,87, pied sur le pied) sinon il « grandit » et les
  écritures se dédoublent pendant le fondu ; fond sous l'ancien pot bouché (inpaint) ; flou 0,6 (netteté de l'anneau mesurée :
  GPT 129, plan 58) ; gain de couleur par moyenne ; ombre de contact ; caméra suivie par ECC affine sur le bas gauche (25 px de
  dérive sur le plan) ; fondu de 6 images quand la main lâche le pot (image 56 du plan).
- Temps : environ 40 min pour l'essai, trop long pour l'élève (« énorme le temps que tu as pris ») : pour les plans suivants,
  reprendre directement ce script (GrabCut + mise à l'échelle dès le départ).

## 03/12/2026 — MB1470 HD, pots TENUS EN MAIN (2:45 pot au ruban posé par la main, 3:47-3:56 et 3:56-4:04 papi qui parle)
Demande de l'élève : même méthode que le pot sur la table (image GPT Image 2 + collage, sans Kling), pour les 3 plans où le pot bouge avec la main. 30 crédits Kie (3 images), 0 Kling.
- Image de référence : une image nette du plan (pot bien de face, peu de doigts devant), envoyée à Kie avec la photo du vrai flacon. Consignes : `exemples/MB1470_HD/pots_en_main/taches.json` (« doigts exactement aux mêmes places », « garder le nœud de ruban rouge » pour le plan au ruban).
- Vérifier chaque mot : GPT a écrit « 100% Végant » sur le badge du plan au ruban → `corriger_badge.py gpt.png photo.jpg 826,1865,960,1990 460,870,610,1025 gpt_corrige.png` (ellipse du badge mesurée, vrai badge de la photo posé dessus, couleurs calées). Les 2 autres images étaient justes.
- Collage : `python3 pot_en_main.py seg.mp4 debut fin ref gpt.png x0,y0,x1,y1 nom [ruban] [sans=0]` (boîte = zone du pot sur l'image de référence) → `nom_frames.npy` + `nom_ref.jpg` (avant | après | masque). Puis écrire les images sans perte et les remettre avec `--remplacer`.
  - calage GPT → plan : ECC sur le décor puis similitude SIFT étiquette → étiquette (homographie complète : déformée sur un plan, à éviter) ;
  - suivi : homographie SIFT de l'étiquette (référence → image n), de proche en proche si l'image est floue ; coins lissés par Savitzky-Golay (une moyenne sur 5 images retardait le geste rapide du début : pot décalé de 20 px) ; images de début mal suivies prolongées depuis les bonnes voisines ;
  - masque : silhouette du pot (rose de l'étiquette + plastique clair + ruban, reliés, trous bouchés) moins la « peau ». ATTENTION ici la peau a la même teinte que le rose de l'étiquette (rouge 168-179) : c'est la saturation qui les sépare (peau 25-125, étiquette 150-240). Les bords adoucis des lettres (rose → blanc) passent pour de la peau : dilater le rose de 7 px avant. Le plastique blanc tiède très clair (saturation < 45, luminosité > 150) n'est pas de la peau (sinon un morceau du vieux bouchon reste) ;
  - couleurs : niveaux du blanc et du rose du nouveau pot calés sur ceux de l'ancien pot (le gain pris sur le décor éclaircissait trop le pot de 3:47 : +26 %) ; flou choisi pour avoir la même netteté que le décor.
  - 1re image du plan au ruban (geste très rapide, flou) laissée telle quelle (`sans=0`) : 1/30 s, invisible.
- Temps : environ 25 s par plan pour le collage ; le plus long a été de régler les masques (peau/rose) : maintenant réglés pour ce genre d'image.

## 09/12/2026 — Châle chauffant : plan « caméra thermique » (preuve que ça chauffe), réussi du premier coup
Idée : un plan que les pubs concurrentes n'ont pas. Vue caméra thermique, le châle passe du bleu (froid) à l'orange-jaune (chaud) en partant du bouton.
Coût : 4,5 crédits Higgsfield (abonnement de l'élève, 0 € de plus), environ 3 min en tout.
1. Image froide : Higgsfield `gpt_image_2_6`, 9:16 (0,75 crédit). Consigne : « thermal infrared camera, ironbow palette », pièce froide bleu/violet, visage et mains jaune-orange, châle encore froid bleu-violet, doigt sur le bouton rond, « no text, no numbers, no UI ».
2. Image chaude : même modèle, `medias` = l'image froide (rôle `image`, corrigé en `image_references`) (0,75 crédit). Consigne : « recreate this exact image… only change: the shawl is now heated » : composition identique.
3. Vidéo : `kling_o3_flf`, `start_image` = froide, `end_image` = chaude, `mode` std, `duration` 3, `sound` "off" (3 crédits ; 3,75 avec le son). Consigne : la chaleur part du bouton et se répand, caméra fixe, pas de clignement d'yeux demandé.
4. Habillage gratuit (PIL + ffmpeg) : agrandi en 1080x1920 (lanczos + unsharp), dernière image tenue 0,6 s, badge « ● CAMÉRA THERMIQUE » en haut (point rouge dessiné : Montserrat n'a pas le caractère ●), échelle CHAUD/FROID à droite, texte « Un clic… / et il chauffe partout » en bas.
