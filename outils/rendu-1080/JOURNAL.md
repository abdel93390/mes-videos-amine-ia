# Journal du rendu 1080

## v1 — 27-28/11/2026 (MYBEET, 360x640 → 1080x1920)
- Agrandir la vidéo finie (premier essai) rendait sous-titres et badges flous. Rendre directement en 1080 (base agrandie, patchs ×3, photos natives) : texte net.
- Rendu 1080 avec rendu.py : environ 35 min pour 8 min 23 (4 cœurs). Fichier crf 19 : 292 Mo ; recompressé à 98 Mo (1,45 Mbit/s) → 15 % de netteté perdue. Désormais crf 20 dans rendu.py et plus de recompression.
- Revue seconde par seconde : aucun défaut visible (texte d'origine, taches, plans remplacés) ; seule la finesse était en dessous de l'original → outils/ia-nettete.
- Comparaison « concurrent | notre version » côte à côte envoyée à l'élève (environ 99 Mo pour 8 min, 2 parties).

## v2 — 28/11/2026 : version courte et couverture (en cours de test sur MYBEET)
- `version_courte.py` : garde des groupes de phrases, coupés exactement entre deux phrases (début = 1re lettre dite, fin = +0,35 s sans toucher la phrase suivante), fondus son de 30 ms, une seule compression.
- `couverture.py` : image forte de la vidéo + titre sur cadre sombre arrondi dans le tiers bas (cache le bandeau), pastille du flacon en option, version 4x5.
- 28/11/2026 : rendu 1080 avec karaoké (1 481 patchs) tué sans message par manque de mémoire (13 Go, `oom-kill` dans dmesg). Cause dans rendu.py : chaque calque garde une vue de l'image pleine taille (33 Mo en float32), 400 en cache. `rendu_memoire.py` lance rendu.py inchangé en copiant seulement la zone utile : 430 Mo au lieu de 13 Go. À signaler au formateur (bilan de la fiche).
- Testés sur MYBEET le 28/11 : version courte de 84,7 s (6 morceaux, 48 Mo), coupes vérifiées image par image, texte réécouté (suite logique). Piège corrigé : couper tous les morceaux d'un coup avec trim gardait toute la vidéo 1080 en mémoire (tué) → un morceau à la fois puis concat.
- Couverture : le cadre du titre doit être opaque et plus large que le bandeau (sinon le sous-titre de la vidéo se voit à travers et sur les côtés) ; pastille du flacon recadrée sur la bouteille (--photo-centre 0.29,0.52 --photo-taille 0.58 pour img1 Betalia).

## v3 — 28/11/2026 : finir_karaoke.py (MYBEET 1435027404874910, 5 min 37, source HD 720x1280)
- Base : sous-titres polonais effacés avec le vrai fond (fond-reel), textes français posés en HD, netteté IA (agrandir_rapide.py --int8).
- Il manquait le karaoké des sous-titres À OMBRE (bandeau.py ne fait que le bandeau blanc) : finir_karaoke.py dessine les sous-titres
  exactement comme rendu.py, le mot dit en rose Betalia (216,27,96), « ! » et « ? » restent avec leur mot.
- Essai 582 images : 20 s, mots en rose bien calés sur la voix, accroche en haut, rien d'autre changé.
- Fond déjà rose ou rouge derrière le mot dit (pull rouge du petit-fils, 5:07 et 5:15) : le rose ne se lisait plus. Le mot passe tout seul
  en jaune (`--autre 255,214,0`) quand plus de 20 % de la zone derrière lui est proche du rose. Vérifié sur l'extrait 9060-9520 (`--essai`).
- `--essai A-B` : essai sur un passage avec un extrait agrandi vite (ffmpeg), sans attendre la netteté IA de toute la vidéo.

## karaoke_sans_bandeau.py (28/11/2026, MYB3 MyBeet → Betalia, 85 s)
Le karaoké de `bandeau.py` écrit dans un bandeau blanc. Sur MYB3, les sous-titres d'origine (blancs à contour) étaient effacés : l'élève a choisi le karaoké rose Betalia sur des sous-titres blancs à ombre, sans bandeau. Même découpage que rendu.py (mode « mots »), un texte par morceau de ligne et par mot dit. Aperçu vérifié sur 3 images.
- 28/11/2026, essais envoyés à l'élève : 3 accroches (85, 92, 95 s), accroche écrite 3 s, version 4:5 avec fond flou, fond musical composé (douce / espoir) — FreePD (musique du domaine public) a fermé, d'où la musique composée par le script —, comparaison de voix (clone / Guillaume / Adrien, voix françaises de la bibliothèque ElevenLabs, 702 caractères), proposition de version « sûre » pour Meta (10 phrases).

## finir_karaoke v2 — 28/11/2026 (MYBEET 1435027404874910, 5 min 37)
- finir_karaoke : `--couleurs leger` (vibrance 0,15, contraste 1,05, un peu plus chaud ; `marque` = le double) appliqué par ffmpeg sur la base,
  sauf `--sans-couleurs` (plans du produit : page du téléphone, flacon, image de fin) ; textes, bulles et sous-titres jamais touchés.
- Bulles de l'offre : textes de la fiche avec `"fond"` (bulle rose Betalia arrondie) et `"fondu": [6, 4]`, une par argument dit
  (Betalia, 1 100 mg, fer + vitamine C, 2 gélules, 2 achetées + 1 offerte, garantie 90 jours), y = 1110 et 1225 (au-dessus des
  sous-titres, sous les visages). Essai 9420-9900 : lisibles sur tous les fonds.
- `--inserer extrait.mp4:liste.json` : images corrigées après la netteté IA (passées à l'IA à part, même calibrage int8 copié),
  mises à la place de la base sans refaire toute l'IA. Utilisé pour les fondus des étiquettes JOUR (voir RECETTE, erreurs).
- version_courte.py : `--decalage 3.9333` quand la vidéo finie a été coupée au début (sinon les morceaux tombent 4 s trop tard).

## finir_karaoke v3 — 29/11/2026 : sous-titres NETS (l'élève : « il reste du flou à côté de chaque sous-titre »)
- Mesure : la zone effacée n'était pas floue (autour des lettres effacées, 1,4 fois plus de détails que l'original ; zone refaite aussi nette
  que le décor). Le « flou » vu par l'élève était l'ombre floue (flou 3,6 px) autour des lettres françaises : un halo noir autour de chaque sous-titre.
- Nouveau style « net » : `"contour": 4` (contour noir franc), `"decalage": [2, 3]` (petite ombre nette), `"flou": 0`, `"espace_mots": 6`
  (mots dessinés un par un : sans écart, le contour collait les mots, « C'estle signal »). Accroche : `flou 0, decalage [0,0], trait 4`, doubles espaces.
- Essais sur fond sombre, mains, pull rouge : plus aucun halo, lisible partout.

## fond_sombre_fini.py v1 — 02/12/2026 (FB1464, à partir de la v08 livrée)
- Besoin : l'élève voyait toujours le flou à côté des sous-titres dans les v01 à v08 ; les v09 à v12 (déjà corrigées) n'étaient que dans une ancienne conversation (160 Mo, pas dans le dépôt) et le dossier de travail avait disparu.
- Repérage : le tableau noir est presque aussi sombre que l'ombre des lettres (médiane 44), donc l'ombre ne suffit pas ; un sous-titre = bloc de blanc pur (lum > 225, peu saturé), densité 0,08 à 0,35, centré, 1 ou 2 lignes. La craie reste sous 215 sur ce tableau.
- Piège : calcul de luminosité en int16 → débordement, aucun sous-titre trouvé. Toujours int32.
- Les anciens sous-titres polonais sont repérés dans la moitié gauche de FB1464_comparaison (540x960, 4 987 images contre 4 988 : calées).
- À 2:50, un sous-titre passe sur le flacon Betalia : laissé sans fond (le flacon collé n'a pas de flou d'effacement dessous).
- v2 (même jour, après l'extrait de 30 s) : 1) sous-titres de 2 lignes espacées de 25 px : l'outil ne gardait qu'une ligne, l'autre passait grisée sous le fond → lignes réunies (dilatation verticale 33) et texte pris dans tout le cadre du sous-titre ; 2) le dernier texte restait affiché 2 s de trop (vieux texte sans voix) → prolongation coupée par défaut (`--prolonge 0`).
- v3 : repérage 13 fois plus rapide (0,39 s → 0,03 s par image) : la dilatation rectangulaire 33x31 de scipy (binary_dilation) remplacée par deux maximum_filter1d, même résultat. Avant : plus de 30 min de repérage pour 3 min 28.
- v4 : 1) la peau de la main (r-g > 70) était prise pour l'étiquette rose du produit → 13 sous-titres laissés sans fond à tort ; test du produit = rose/bordeaux avec b > g (la peau a b < g). 2) le bâton de craie blanc dans la main était pris pour un sous-titre (2:21) → un sous-titre doit compter au moins 5 blocs blancs séparés (les lettres).
- v5 : un mot écrit à la craie juste au-dessus du sous-titre (« À FROID », 2:17 et 2:20) se collait à lui → bloc refusé, sous-titre sans fond. Désormais une ligne à la fois (dilatation verticale 21), puis les lignes voisines (moins de 45 px) et centrées sont réunies ; la craie décentrée n'est pas réunie.

## 02/12/2026 — fond_sombre_fini.py v6 (FB1464, plans du flacon Betalia)
- Problème vu avant l'envoi : sur les plans du flacon (2:44 à 2:52), le fond prenait aussi la place des anciens sous-titres polonais et montait jusque sur le bas du flacon et les gélules.
- Correction : on repère sur chaque image la dernière ligne rose/bordeaux du produit au centre ; le haut du fond reste 24 px dessous. Si le fond ne peut plus couvrir le sous-titre sans toucher le produit, le sous-titre est laissé sans fond (comme avant pour un sous-titre posé sur le produit).
- Bâton de craie dans la main qui passe sur le sous-titre (2:51) : le sous-titre n'était plus reconnu au début (le fond apparaissait en cours de phrase) et un bout de craie restait blanc par-dessus le fond. Les objets blancs ÉPAIS (craie, flacon blanc) sont maintenant écartés : une lettre est fine, eux non (ouverture de 11 px). Le fond est là du début à la fin de la phrase, la craie passe dessous.
- Test : extrait 2:38–2:54 rendu, images avant | après à 2:45.8, 2:50.9, 2:51.1, 2:51.3, 2:51.5 : flacon et gélules intacts, fond continu.

## 02/12/2026 — fond_sombre_fini.py v7 (vérification de toute la vidéo FB1464 avant envoi)
- Raté vu à 3:20 : « il faudra attendre un an », la craie touchait « un an » ; ce bout de phrase n'était pas dans la zone du texte et le « u » passait sous le fond. Correction : les sous-titres sont centrés, la zone du texte et le fond sont rendus symétriques autour du milieu de l'image (une main ou la craie qui cache un bout de phrase ne la coupe plus). Même cas réglé à 2:29 (« omme la pasteurisatior »).
- Fond qui disparaissait 1 à 3 images entre deux phrases (clignotement, ex. 2:29.96 → 2:30.08) : les trous de 4 images au plus entre deux sous-titres sont comblés.
- Le bâton de craie : seul son cœur épais (et 4 px autour) passe sous le fond, plus tout l'objet blanc qui le touche (une lettre collée à la craie restait sinon sous le fond).
- Repérage : essai de secours sans les grands traits de craie peu remplis, puis sans le dessin fixe des 3 s précédentes. Ne suffit pas encore pour les 3 dernières phrases (3:22 à 3:28, dessin « AJOUTE AU PANIER » qui bouge) : elles restent sans fond, comme dans v08 (pas de flou visible à cet endroit).
- Test : extraits 3:06–3:28 et 2:25–2:33 rendus, images avant | après regardées.

## 02/12/2026 — fond_sombre_fini.py v8 et v9 (l'élève : « le filtre noir disparaît, réapparaît… vers 2:43–2:53 »)
- Cause 1 : le repérage image par image perdait le sous-titre quand la main dessinait à la craie à côté (2:52, 2:53, 2:55, 2:59). v8 : SUIVI — une phrase repérée reste suivie (avant et après) tant que 75 % de ses pixels blancs sont encore là (le sous-titre est incrusté par-dessus la main, ses lettres restent blanches).
- 2:54 « C'est la couleur » : la 1re ligne était coupée en haut (zone du texte = 2e ligne seulement). Rendu : on reprend les lettres entières au-dessus et au-dessous (petites et déjà en partie dans le texte, ou entourées de contour noir).
- Cause 2 : sous-titres sur un dessin à la craie jamais repérés (2:23, 2:31, 2:33, 3:12, 3:18, 3:22, 3:26). v9 : repérage de secours par le CONTOUR NOIR des lettres (la craie et l'étiquette du flacon n'en ont pas) ; bouchon blanc du flacon refusé (ligne collée en haut de la bande).
- Cause 3 : sous-titres posés sur le flacon, laissés sans fond exprès. L'élève a choisi (02/12) : fond aussi sur le flacon (`--fond-sur-produit`, fond serré autour des lettres).
- Contrôle de TOUTE la vidéo (nouveau) : `controle_fond.py avant.mp4 apres.mp4 c.npy` puis `controle_fond_trous.py c.npy 300` liste chaque moment où du texte blanc à contour noir est à l'écran sans fond. Regarder chaque moment listé (certains sont des dessins à la craie, pas des sous-titres). v14 : 24 moments ; v15 (v8) : 10 ; v16 (v9) : voir plus bas.

## 02/12/2026 — fond_sombre_fini.py v10 (MYBEET v03, 5 min 33, 30 images/s ; autre session que la v9)
- Cadence : l'outil supposait 24 images/s (FB1464). MYBEET est en 30 : la vidéo sortie aurait duré 6 min 56 au lieu de 5 min 33, image décalée du son. La cadence est maintenant lue dans la vidéo finie (encodage, aperçus, temps affichés, mémoire du dessin à la craie fixe).
- Lettres grignotées sous le fond : le « t » de « Qu'est-ce » et de « tu » perdait sa barre (police grasse de MYBEET, traits de 8 px). Le croisement du « t » survivait au test des objets épais (craie) et passait sous le fond. Un objet n'est plus « épais » que s'il fait au moins 100 px après l'ouverture ou au moins 4,6 px du bord au milieu (le « t » : 61 px, 4,2 px ; la craie de FB1464, même à moitié cachée : 72 px et plus, 5 px et plus).
- Trous entre deux phrases : comblés jusqu'à 0,17 s (4 images à 24 i/s, 5 à 30 i/s, avant 4 images fixes). Option `--combler 0.5` : jusqu'à 0,5 s si l'ancien sous-titre était là (zone effacée par l'IA visible un instant entre deux fonds sinon). Défaut 0 : sur FB1464 le fond vide cachait le bécher dessiné à la craie.
- Test de non-régression FB1464 sur la v7 (extraits 2:25–2:35, 2:38–2:54, 3:06–3:28, v7 et ces corrections rendus presque sans perte et comparés image par image) : 2:38–2:54 identique ; ailleurs 13 images changent, fond un peu plus large et centré sur la phrase (« comme la pasteurisation »), rien de perdu.
- Test MYBEET : 30 premières secondes, 15 sous-titres trouvés, lettres entières, anciens sous-titres tous sous un fond (avec `--combler 0.5`).

## 02/12/2026 — v16 contrôlée, puis v11 (cette session ; fusion avec la v10 MYBEET de l'autre session)
- v16 (v9, fond aussi sur le flacon) : contrôle = 1 seul moment signalé (2:24, dessin à la craie, pas un sous-titre). Mais en regardant la planche image par image : « par jour, » (2:48, sur le flacon) sans fond, et « c'est deux / boîtes achetées, » (3:10) avec la 1re ligne au-dessus du fond.
- Corrections de cette session : le fond s'agrandit pour couvrir toutes les lignes du sous-titre retrouvées dans l'image (jamais au-dessus du produit) ; trou jusqu'à 30 images comblé quand l'ancien sous-titre polonais est là (ou entre deux phrases écrites sur le flacon) et que le texte blanc reste. Testé sur 2:35–3:02 et 3:06–3:28.
- Leçon : le contrôle automatique ne suffit pas (un mot court sur le flacon passe sous le seuil) ; toujours regarder aussi la planche à 4 images/s sur les passages difficiles (craie, produit, main).
- v11 = v10 MYBEET (cadence lue, « t » gras entiers, `--combler`) + le fond qui couvre toutes les lignes et les trous jusqu'à 1,25 s quand le texte blanc reste (sans agrandir le fond serré du flacon).

## 02/12/2026 — fond_sombre_fini.py v12 (MB1470 v10, karaoké rose et jaune, 4 min 19 ; ajouté à la v11 FB1464 + MYBEET)
- Essai de la v7 sur 5 images de MB1470 : 1 seul sous-titre trouvé, et laissé sans fond.
  - Le mot dit en rose (216,27,96) était pris pour l'étiquette Betalia, qui a le même rose. Et il passait sous le fond, assombri (luminosité 91).
  - Les pulls et pyjamas rouges de Noël étaient pris pour le produit (test b > g + 10).
- Lettres = blanc pur OU mot karaoké en couleur (rose, jaune 255,212,0 sur les photos ; `--couleurs-mots`), fin (ouverture carrée 11) et bordé de son contour noir. Le mot en couleur reste entier au-dessus du fond (part de couleur par projection).
- Produit = rose/bordeaux avec b > g + 30 (`--rose-bg`) et ZONE ÉPAISSE : un mot rose n'est pas le produit. Valeurs de b - g : étiquette 75-90, gélules ~48, pull rouge < 20.
  - Le produit n'est cherché que dans les colonnes du fond : le petit pot posé sur le côté (4:05-4:13) ne compte plus.
  - Marge sous le produit : 12 px (24 avant), aussi pour le « plancher » de la v11.
- Flocons blancs du pull collés au sous-titre (0:16, « Et il est où, » raté) :
  - une lettre doit avoir du noir (lum < 40) à moins de 12 px, et les poussières de moins de 10 px sont retirées ;
  - les morceaux d'une même ligne sont réunis même si l'espace entre deux mots dépasse 31 px ;
  - une 2e ligne courte (« un », « de ») est réunie à la ligne principale.
- Cette règle du contour noir est choisie toute seule :
  - FB1464 (ancienne ombre floue, lettres sur la main, 2:16) : 4,7 % du blanc n'a pas de noir autour, donc tout le blanc compte, comme avant ;
  - MB1470 (contour noir franc) : 0,03 %, donc règle stricte.
- Bandeau blanc d'offre juste au-dessus du sous-titre (2:44, « BETALIA · 2 ACHETÉES… ») : le fond commence sous lui. Le plancher l'empêche aussi de remonter quand le fond s'agrandit au rendu (v11).
- Deux morceaux de la même phrase (ou deux phrases de même taille) à 4 images au plus : un seul fond, qui ne saute pas (le suivi de v9 coupait « papi est tout rouge » en deux, avec le haut du fond décalé de 3 px).
- Tests :
  - MB1470 0-30 s : 471 images avec sous-titre, toutes avec fond ; images avant | après regardées ; « t » entiers.
  - FB1464 2:14-2:19 : identique à v11.
  - FB1464 2:50-2:56 : même phrases couvertes que v11, fond de quelques pixels plus haut sous les gélules (marge 12).
- Vitesse : 2 min pour 30 s sur 4 cœurs.

## 02/12/2026 — fond_sombre_fini.py v13 (MYBEET v03, vidéo entière)
- Phrases très courtes jamais reconnues (« Non. » à 0:36 : 4 signes, il en fallait 5 à cause du bâton de craie) : reconnues à 3 lettres si elles ont leur contour noir (la craie n'en a pas). Testé sur 0:34–0:40 : « Non. » a son fond.
- Arrêt à 3:44 (« Width and height must be >= 0 ») avec `--fond-sur-produit` + `--combler` (téléphone rose) : fond agrandi dans un trou entre deux phrases, remonté sous le produit, hauteur négative. Garde-fou : si le fond agrandi ferait moins de 30 px de haut, le fond de la phrase est gardé tel quel (la v12 ne l'agrandit déjà plus quand il est serré sur le flacon).

## 02/12/2026 — fond_sombre_fini.py v14 (MB1470 v10, vidéo entière, avec `--fond-sur-produit` ; ajouté à la v13 MYBEET)
- Rendu complet v12 regardé seconde par seconde : 3 moments sans fond.
  - 1:28, « ans. » seul à l'écran : un mot de 3 lettres n'était pas reconnu. Un mot karaoké en couleur suffit maintenant à 2 lettres (la craie est blanche, elle ne passe pas).
  - 2:45 (papi, pull bordeaux) et 4:08-4:10 (petit pot Betalia sous la phrase) : pris pour le produit, donc laissés sans fond. Choix de l'élève pour FB1464 appliqué : `--fond-sur-produit` (fond serré autour des lettres).
- Fond serré : il remontait sur le bas du bandeau blanc « 2 ACHETÉES = LA 3e OFFERTE » (2:45, coins blancs visibles). Il reste maintenant sous le bandeau, et le plancher l'empêche d'y remonter au rendu.
- Petites taches roses près des lettres blanches sur la photo rose (2:45, « complément ») : le fond rose (162,14,79) vu entre une lettre et son contour passait pour le bord d'un mot rose. La couleur n'est gardée qu'autour du cœur des lettres en couleur (à moins de 40 de leur couleur ; ce fond en est à 45-55).
- Tests : 4 passages MB1470 (1:25, 2:43, 3:58, 4:06) : 0 sous-titre sans fond, comparé à la fiche ; images avant | après zoomées ; v14 = v13 de cette session sur ces 4 passages.

## 02/12/2026 — fond_sombre_fini.py v15 (MB1470, rendu complet v14 contrôlé avec la fiche)
- Contrôle de la v14 sur toute la vidéo (images avec sous-titre d'après la fiche / images avec fond) : 2 moments sans fond, « Betalia. » (3:48) et « C. » (3:55), mots jaunes seuls sur la photo rose. Le fond rose épais les faisait prendre pour le produit, et le repérage des phrases courtes ne prenait que les lettres blanches : il prend maintenant aussi les mots karaoké en couleur.
- Liseré rose au-dessus d'un mot jaune sur la photo rose : la couleur rose était gardée autour de toutes les lettres en couleur. Chaque couleur n'est plus gardée qu'autour de ses propres lettres.
- Tests : 3:46-3:58 : 0 sous-titre sans fond ; zoom ×3 sur « Betalia. », « C. », « vrai » (rose) et « complément. » (jaune) : rien autour des lettres.
## 02/12/2026 — remplacer_plan.py : lecture des images clés
- Arrêt « could not convert string to float: '0.000000,' » sur MYBEET (fond sombre) : ffprobe écrit parfois une virgule en trop après l'heure de la 1re image clé. La virgule est retirée avant la lecture. Testé : les 3 titres JOUR 14/30/60 corrigés posés dans la version finale.
- Les images gardées du morceau réencodé sortaient 1 niveau plus sombres (écart moyen -1,1 sur R, G et B, mesuré sur MYBEET, netteté identique) : elles passaient par le RVB. Le morceau est maintenant lu, modifié et réencodé en yuv420p, le format de la vidéo finie ; seules les images du plan sont converties.

## 02/12/2026 — MYBEET : vidéo finie repassée en HD (`repasser_en_hd.py`)
- Source HD 720x1280 reçue après la livraison de la v04 (faite depuis 360x640). Même image que la source SD, 118 images coupées au début de la finie.
- Essai 30 s : visages et objets nets (HD + IA), sous-titres, fonds sombres, mention IA en haut gardés de la finie. Les lettres fines de « Wygenerowane przez AI » ressortaient à côté de « Généré par IA » : textes des bords repris en rectangle entier (marge 30 px). Petites taches d'écart entre les deux IA ignorées (on garde la HD).
- Fond sombre arrondi derrière « JOUR 14/30/60 » (demande de l'élève) : rectangle 300-780 x 1110-1250, opacité 0,8 qui suit le fondu du titre ; lettres reprises de l'image la plus blanche du titre.

## 02/12/2026 — karaoke_fond_sombre.py (MYBEET 8 min 23 « escalier », refait sur la source HD 720x1280)
- La version 1080 du 28/11 n'était gardée nulle part (plus de 100 Mo, envoyée seulement dans la conversation) ; restaient la v01 (360x640, bandeau blanc) et sa fiche. La source HD tombe image pour image sur la v01 (décalage 0, vérifié au début, au milieu et à la fin).
- Sous-titres repris des 265 patchs du bandeau de la v01 (images exactes), mots de la voix par Groq (1 082 mots) : 965 mots sur 1 282 calés sur la voix (75 %), les autres à l'horloge par lettres.
- Essai 10 s (effaceur v5 --jaune, IA de netteté int8 0,75 s/image, karaoké fond sombre) : 13 s de rendu pour 300 images ; sous-titres nets, fond qui couvre toute l'ancienne zone.

## 02/12/2026 — MYBEET 5 min 33 repassé en HD : fondus et rose (`repasser_en_hd.py`)
- Vérification du passage 67-100 s (morceau 3) : 3 défauts. Rose sur la blouse blanche à 83 s (« mois, » : sa boîte, mal coupée, allait jusqu'à x=895, hors du fond sombre) et trait rose sur le stéthoscope à 55 s (pris pour un mot) : la couleur est maintenant limitée au fond sombre (zone sombre de plus de 3 000 px et ses trous = les lettres). `controle_debord.py` a trouvé 7 mots qui débordaient sur 234 dans les 4 premiers morceaux (2 morceaux à refaire).
- Ancien texte polonais visible 1/30 à 4/30 s sur les fondus : 7 cartes qui apparaissent (85-100 s) et 2 barres de recherche qui disparaissent en rétrécissant (88,7 s et 94,2 s), déjà dans la v04 livrée. `fondus_ancien_texte.py` : 17 images refaites (carte traduite posée à la même opacité ; barre traduite mise à la taille de la barre qui rétrécit). 1er essai raté sur 3 images (la barre change de hauteur) et 2 restes pâles (fond pris 1 image trop tard) : corrigés, chaque image regardée avant | après. Puis `--remplacer-finie` et `--plans-finie 2463-2752,2832-3033` (écrans du téléphone pris en entier dans la finie : la HD y montrait encore du polonais).
- Plans de cartes : la petite étiquette « ZDROWIE » (au lieu de « SANTÉ ») revenait de la HD, trop petite pour la comparaison floue. Tout plan avec de petits textes refaits (cartes, page produit sur un téléphone) : `--plans-finie` sur le plan entier, de coupe à coupe (MYBEET : 2463-2752, 2832-3033, 3000-3033, 6645-6781).

## 02/12/2026 — karaoke_fond_sombre.py : rendu final en une passe (MYBEET 8 min 23 « escalier »)
- Ajouts pour faire tout le rendu final en UNE passe (une seule compression) : `--inserer clip:debut[:plages]` (plans photos Betalia, post-it refaits en 1080), `--remplacements` (comme la fiche, `aller_retour` ; images prises dans la base déjà retouchée), `--patches` + `--echelle-patches 3` (patchs 360x640 de la v01 tracés comme rendu.py), `--positions a-b:y` (sous-titres plus bas sur les photos du flacon pour ne pas cacher l'étiquette : 1800, 1700 sur la photo carrée, 1640 au-dessus du badge « 2+1 OFFERTE »).
- Deux sous-titres qui se suivent avec le même texte (coupés en deux dans la v01, « rendez-vous chez le cardiologue, ») : fusionnés, sinon le karaoké repartait du 1er mot au milieu de la phrase. 265 -> 244 sous-titres, 991 mots sur 1 165 calés sur la voix (85 %).
- Tests sur base 1080 provisoire : 12000-12299 (post-it en main effacé, gros plan « CARDIOLOGUE – APPELER », plans remplacés, « TROIS SEMAINES PLUS TARD ») et 14050-fin (photos, carte de fin) : 24 s et 64 s de rendu.

## 02/12/2026 — `fond_sombre_fini.py` v17 : karaoké sur la vidéo finie, couleur sur le flacon
- `--karaoke plan.json` (plan de `outils/sous-titres-karaoke/mots_dans_fond.py`) : boîte de chaque mot fixée pour toute la phrase.
- Couleur seulement près du contour noir des lettres de la vidéo d'origine : « EXTRAIT » de l'étiquette, vu à travers le fond serré sur le flacon, sortait en jaune (FB1464 2:48).
- `--couleur-sur-produit` (jaune 255,212,0 par défaut) : une phrase posée en partie sur le flacon rose prend le jaune (le rose ne s'y lit pas), **une seule couleur par phrase** (1er essai : « avec » rose puis « et vitamine » jaune).
- Essai écarté : assombrir les lettres de l'étiquette sous le fond (lettres sans contour noir) : elles touchent les lettres du sous-titre dans la v08, qui perdaient des morceaux (« p..oûr, »). Le flacon garde le rendu de la v17.
- Reste connu : 1 image (1/24 s) au début de certaines phrases sans fond, et 1 image de fond vide à la fin (déjà dans la v17).

## 02/12/2026 — `sous_titre_sous_produit.py` : sous-titre de fin posé sur le flacon (MYBEET v05 HD)
- Défaut trouvé à la vérification du dernier morceau (déjà dans la v04 livrée) : 331,6-332,9 s, « si vous n'étiez » écrit en blanc sur le bas du flacon Betalia (le flacon grossit pendant le zoom de fin), lettres collées, illisible ; seul « plus là. » était dans le fond sombre.
- Effacé avec l'image 9988 (juste après, sans sous-titre) alignée sur chaque image par ECC affine, de la plus proche à la plus lointaine (zoom de 10 % entre 9949 et 9988, alignement 0,97 à 0,9998), gain de couleur mesuré autour de la zone : bas du flacon et dalles refaits sans couture (regardé à 1:1).
- Réécrit sous le flacon : fond 369,1400-710,1543 (bas du flacon + ombre à 1392 sur la dernière image), 2 lignes, même style que la fiche (DM Sans 600, 49,5). Mot dit en rose par le karaoké : heures des 5 mots prises dans une transcription Groq de la voix finale (« si » 331,63, « vous » 331,74, « n'étiez » 331,88, « plus » 332,10, « là. » 332,36).
- Testé depuis le dépôt sur la v05 : mêmes images que l'essai (écart moyen 0,006 niveau). 39 images, 1 min 20.
## 03/12/2026 — `fond_sombre_fini.py` v18 : fond serré sans fond vide, couleur des lettres fines
- v18 de FB1464 vérifiée 1 image/s : fonds vides 1-2 images entre deux phrases (32 s, 51 s, 87 s, 135 s). Le trou court était comblé pour cacher l'ancienne zone, inutile avec le fond serré : plus comblé entre deux phrases à fond serré (sauf texte qui reste, « par jour, »). Le plan karaoké donne aussi les images où un texte est vu (`presents`) : pas de fond au début ou à la fin d'une phrase sans texte (8 images au plus).
- Couleur « près du contour noir » seulement sur le produit : l'ombre de la v08 est décalée en bas à droite (3,4 px), le jambage gauche des « l », « t », « c » restait blanc partout ailleurs.
- 03/12 : le conteneur de la session a redémarré deux fois pendant la nuit (vers 0 h 30 et 2 h) en coupant les calculs en cours. Rendu final donc fait en morceaux de 3 000 images (image seule, `--debut/--fin` + `--base-debut` sur une liste des seuls morceaux IA utiles, sans décoder ce qui précède), recollés sans recompression, puis le son posé une seule fois. Un plan inséré absent et hors du passage rendu est ignoré (le post-it de 12000 n'existe pas encore quand on rend le début). 3 000 images en 5 min 30 à 6 min 30 (preset slow, crf 20, en priorité basse à côté de l'IA).
- Vérification du début (0-5999, `verifier.py`) : netteté 3,7 fois l'original en médiane, aucune seconde sous 0,9 ; écarts seulement sur le post-it traduit (2:33-2:37) et des plans au soleil ; zone effacée sans fond sombre sur 3 images seulement (fausse détection en plein mouvement, aucun reste).

## 03/12/2026 — `fond_sombre_fini.py` v19 (suite de la v18 ci-dessus)
- v19 (03/12) : la règle « pas de fond au bord d'une phrase sans texte » se fiait au plan karaoké, qui ne voit pas les mots courts : « ça, » (1:05, 0,6 s), « pas, » (0:32), « semaines : », « confiance, » restaient sans fond (6 endroits, 32 images). Maintenant : une image est vide quand le cadre du sous-titre n'a aucune lettre blanche bordée de noir (mesuré : 0 dans les trous, 440 à 9 000 avec un mot, même court ; la craie seule n'a pas de contour).

## 03/12/2026 — MYBEET 8 min 23 HD : fin du rendu et livraison
- Avant le dernier morceau (6:40-8:23), deux trous étaient bouchés par un plan joué à l'endroit puis à l'envers (`remplacements.json`, mode `aller_retour`, repris de la v01). C'est interdit par l'élève (« des mouvements bizarres »), donc on a mis de vrais plans à la place : le post-it tenu à la main est gardé avec son texte effacé (`postit.py`, mode `encre`) ; à la place du flacon concurrent qui verse les gélules, la photo du flacon Betalia pendant 1,3 s (`--inserer`), puis la vraie main avec les gélules.
- Sur cette photo, le sous-titre à sa hauteur normale cachait « 60 gélules / 100 % végan » : `--positions 12142-12180:1800`. Le sous-titre change de hauteur à la coupe, comme sur les autres photos du flacon.
- Vérification de toute la vidéo (`verifier.py --decalage` sur chaque morceau) : aucune seconde moins nette que l'original, sauf les écrans noirs « … PLUS TARD », où le texte français est plus court. Les écarts viennent tous des photos et des textes traduits.
- Son : -16,7 → -14,3 LUFS. Décodage complet sans erreur. 15 086 images.
- Vidéo finie : 267 Mo, envoyée dans la conversation. Elle est aussi gardée en 4 parties de moins de 100 Mo (`ffmpeg -f segment -segment_time 126 -segment_start_number 1 -c copy`) dans `livraisons/2026-12-03/MYBEET_HD_FR_9x16_1080/`, avec un .md qui explique comment recoller les parties.
- Piège : ne pas renommer après coup les parties numérotées à partir de 0 avec une boucle (chaque nom écrase la partie suivante). Utiliser `-segment_start_number 1`.
- Piège : `suite_rendu.sh comparer ${@:2}` coupait « NOTRE VERSION » en deux. Il faut appeler `comparer.sh` directement, avec les étiquettes entre guillemets.

## 03/12/2026 — MB1470 v12 : morceau d'images recollé dans le rendu = images figées
- Un morceau coupé avec `ffmpeg -i finie.mp4 -vf "select='between(n,a,b)'" -vsync 0` GARDE la piste son entière et les horodatages
  d'origine (la 1re image commence à 176 s). Relu en rawvideo pour être recollé (remplacements de plans), ffmpeg comble le trou du début
  en répétant la 1re image : 1 500 images figées sur la photo (2:56 à 3:47), vues seulement au débit par tranche (0,5 Mo pour 600 images).
- Toujours couper un morceau à recoller avec `-an -vf "select='between(n\,a\,b)',setpts=N/30/TB" -r 30`, et vérifier avant le rendu
  le nombre d'images décodées : `ffmpeg -i morceau.mp4 -f rawvideo -pix_fmt rgb24 - | wc -c` divisé par largeur x hauteur x 3.
- Après le rendu : comparer le débit par tranche de 300 images avec la version précédente (`ffprobe -show_entries packet=size`) ;
  une tranche presque vide = images figées.


## 03/12/2026 — `fond_sombre_fini.py` v20 : `--redessine`, sous-titre réécrit sur un fond plein (FB1464)
- 3 défauts restaient dans la v21 karaoké (déjà dans la v17) : lettres blanches de l'étiquette du flacon vues à travers le fond (2:47-2:50), grands fonds à la fin où la craie (« PANIER », le « ! », le trait) passait à travers et au-dessus des mots (3:08-3:28), deux phrases mêlées par un fondu enchaîné à 2:43 (« c'confiance, . »).
- `--redessine` : le plan de `mots_par_police.py` donne le texte et la boîte de chaque mot écrite avec la police de la vidéo. Fond plein (0,95) serré autour de ces boîtes (marges 26/16/20), puis la phrase réécrite à la même place (LiberationSans-Bold 45, contour noir 3 px), mot dit en rose partout (le fond plein rend le rose lisible sur le flacon : plus de jaune). Fondu entre deux phrases : la plus proche est écrite, le fond couvre les deux.
- Couleur gardée dans les trous de 1-2 images entre deux morceaux d'une phrase : « confiance, » clignotait rose / blanc / rose à 2:43 (déjà dans la v21).
- Essai sur 2:40-fin (1 148 images, 4 min) : planche 1 image/s propre ; aucune image avec un sous-titre de la base laissé sans fond (`sans_fond` : 147 alertes, toutes de la craie ou les gélules, regardées).
- 1er rendu complet de la v22, défaut trouvé à la vérification : « pas, » (0:32) et « ça, » (1:05), absents du plan, étaient remplacés par la phrase d'à côté. Cause : le plan avait été fait avec la v17, qui n'avait pas de fond sur ces mots courts (`mots_par_police.py` cherche les lettres dans le fond). Corrigé de deux façons : (1) plan refait à partir d'une version à fond serré SANS karaoké (`--serre --fond-sur-produit --crf 12`, mots blancs) : 183 phrases au lieu de 180, « pas, » et « ça, » compris ; (2) sécurité dans `--redessine` : hors des phrases du plan, une phrase voisine n'est écrite que si elle correspond aux lettres de l'image (précision 0,6 et rappel 0,3 ; « pas, » sous « quoi que tu fasses. » : rappel 0,08 à 0,13 ; fondu de 2:43 : 0,63 à 0,71), sinon le style d'avant.
- Opacité du fond réécrit 0,95 → 0,98 : l'ancien texte restait visible en gris pâle là où il diffère du nouveau (« c » de « c'est » pendant le fondu de 2:43).
- Contrôle image par image du texte réécrit (lettres de la base comparées aux lettres écrites) sur le 2e rendu : une phrase restait 1 image de trop sur une image sans texte à 7 endroits (0:01, 0:10, 0:13, 0:27, 0:47, 1:33, 2:10), « et qu'on ne la chauffe jamais, » à la place de « elle garde tous ses nitrates. » pendant 3 images (1:25), « pas, » et « La cuisson, » sans fond 2-3 images (bord de phrase hors du repérage). `juge()` : pas de fond quand l'image n'a aucune lettre ; sinon la phrase du plan dont on voit le plus de lettres ; phrases du plan à 3 images au plus même hors d'un sous-titre repéré ; fond seulement sur les phrases vraiment à l'image. Les 15 images vérifiées avant | après.
- v22 de FB1464 livrée (03/12) : 3 rendus complets de 14 min (redémarrage du conteneur pendant le 3e, relancé). Contrôles : texte réécrit comparé à la base image par image (`controle_texte_reecrit.py`), sous-titre de la base sans fond (`controle_sans_fond.py` : 237 alertes, toutes de la craie, des gélules ou le flacon, regardées), planches 1 image/s sur 208 s, son -14,4 LUFS. Reste connu : pendant le fondu de 2:43 (12 images), « confiance, » est écrit seul, l'ancien « c'est Betalia. » passe sous le fond.

## 03/12/2026 — `revue_passages.py` : vidéo de contrôle des passages produit (MYBEET v08)
- Demande de l'élève : « une vidéo où on voit apparaître le produit, pour savoir si on doit améliorer quelque chose ».
- Passages trouvés dans la v08 (5:33) : téléphone avec la page produit 3:41.0-3:46.5 (6630-6795), flacon sur le plan de travail puis gélules dans la main 3:53.5-4:00.8 (7005-7225), plan final 5:24.5-5:33 (9735-9991). Vidéo de 64 s (normal + ralenti), 38 Mo.
- Recherche du rose de l'étiquette (216x384, une image sur 5) : 31 passages candidats, presque tous faux (sweat rouge de l'enfant, cartes roses de recherche sur le téléphone, mots karaoké roses). La planche toutes les 2 s regardée à l'œil a confirmé les 3 seuls passages.
- Vu au passage : les gélules dans la main (3:56-4:00) sont celles d'origine, petites et un peu floues ; elles passent pour des gélules quelconques. Les changer demanderait une vidéo IA (gélules en mouvement dans la main).

## 03/12/2026 — `couper_passage.py` : passage enlevé d'une vidéo finie (MYBEET v08 -> v09)
- Demande de l'élève : « supprime le passage entre 1:29 et 1:31 ». C'était le gros plan du téléphone dans la voiture (images 2666-2752, 1:28.9-1:31.7, musique seule, aucune réplique) : plan enlevé en entier (2,9 s) pour ne pas laisser 0,7 s de plan.
- Les deux coupes tombaient sur des images clés : aucune image réencodée (1er essai planté sur un morceau vide, corrigé).
- Vérifié : 9 905 images ; empreinte de chaque image identique à la v08 avant et après la coupe ; son calé (décalage 0,0 ms à 60, 120, 200 et 320 s) ; pas de saut de niveau à la coupe ; -14,0 LUFS.
- Comparatif refait avec les mêmes images enlevées du concurrent : synchronisé jusqu'à la fin.

## version_3x4.py v1 — 04/12/2026 (4 pubs Betalia : films 5 min 30 et 8 min 23, squelette 87 s, tableau noir 3 min 28)
- Demande de l'élève : « mets-les en 3x4 ». Recadrage plein écran 1080x1440 au lieu du fond flou de version_4x5.sh (il veut zéro flou).
- Cadre plan par plan (coupes repérées sur l'écart entre images, 270x480) ; score = détails de chaque rangée (gradients) × poids qui favorise le haut (1,2 → 0,8) ; un plan ne quitte le cadre commun que s'il gagne plus de 8 % (avec 3 % et un poids 1,1 → 0,9, des crânes et des têtes étaient coupés au profit du bas).
- Bande des sous-titres repérée seule (rangées où du blanc pur revient le plus souvent, 1 image/s) : 1315-1414 (film), 1358-1461 (dessin animé), 1520-1642 (squelette, texte sans boîte), 1311-1402 (tableau).
- Piège : sur le dessin animé (8 min 23), une dizaine de plans avaient leurs sous-titres placés PLUS BAS (jusqu'à 1873 px, plans produit en fin de vidéo) → détecteur de boîtes (fond sombre neutre + lettres blanches, 2 images/s) qui descend le cadre du plan. Il a aussi des fausses alertes (vestes sombres, machines) qui descendent le cadre pour rien : contrôle visuel obligatoire, corrigé à la main (plans 58, 81, 84).
- Corrections à la main (13 plans sur 304) : gros plan visage moustache (yeux + bouche > front), ouvrier au marteau (tête en haut), vue de dessus avec casques, flacon tenu en bas (squelette : y=400), dessins à la craie en haut ET en bas (compromis), écrans de fin (« 2+1 OFFERTE / GARANTIE 90 JOURS / Lien ci-dessous » + visage : tout ne tient pas → visage + offre + garantie, coupe au ras de la pastille « Lien ci-dessous » ; film : cadre 210-1650 qui garde « 2+1 OFFERTE » en haut et « Lien ci-dessous » en bas).
- Enchaînement sans coupe (gros plan gélules → famille, 481,3-483 s) : le cadre glisse de 370 à 100 pendant le passage rapide SANS sous-titre (sinon le sous-titre bougerait à l'écran).
- Mention « Généré par IA » (0-1,6 s, tout en bas à 1826-1848 px) remise par drawtext (DM Sans 28, y=1398).
- Outil de contrôle utilisé : planche des bandes COUPÉES de chaque plan (haut + bas, en grand), puis images début/milieu/fin des plans douteux avec le cadre proposé en vert : `controle_3x4.py coupe` et `controle_3x4.py plans` (sur le `_plans.json` écrit par `--analyse-seule`).
- Suite le même jour, « video 3 » du Drive = la COMPARAISON côte à côte (polonais | notre version, 1080x960), pas une pub finie : retrouvée par l'API GitHub (écart moyen 2,6 avec la moitié droite) = MB1470 v16 (`claude/loving-allen-o0a3pi`, 2 parties recollées), recadrée depuis cette version HD.
  - Badge « Généré par IA » (pastille grise opaque 456x76, 0 à 5,05 s) découpé avec un masque arrondi et reposé en bas du cadre (`--apres "null[v];movie=badge.png[b];[v][b]overlay=312:1345:enable='lt(t,5.05)'"`) : identique à l'original.
  - Écran de fin trop haut pour 3:4 (offre à 162 px, « Lien ci-dessous » à 1786 px) : gardé offre + garantie + flacon entier, coupe juste au-dessus de « Lien ci-dessous ».
  - Source qui commence à 0,021 s : ffmpeg doublait la 1re image (7783 images au lieu de 7782, décalage 12 ms, invisible). Corrigé en v2 de l'outil par `-fps_mode passthrough`.
- version_3x4.py v2 : glissement sur une seule image (`[y0, y1, t, t]`) qui ne faisait rien en v1 → changement d'un coup. Plan 120 de la vidéo 2 (gélules → famille) : le glissement de 0,55 s faisait bouger le sous-titre (« en plus de ce que prescrit » déjà affiché, le détecteur de boîtes ne le voyait pas sur fond clair qui bouge) → changement d'un coup à l'image 14470, celle où le sous-titre change, au plus fort du mouvement.
- controle_3x4.py `verif` : après le rendu, compare chaque image autour des changements de cadre avec la source recadrée (vidéos 1, 3, 4, 5 : 0 image fausse).

## 09/12/2026 : comparer.sh v2 (châle chauffant Lovéa, 8 pubs de 13 à 39 s)
- Avant : `-shortest` coupait la comparaison à la vidéo la plus courte, donc on ne voyait pas que notre pub « boîte » (25 s) était plus courte que celle du concurrent français (28,5 s). L'élève l'a vu lui-même.
- Maintenant : chaque vidéo en entier (`tpad` clone + `trim` à la plus longue), durée dans l'étiquette (« CONCURRENT FR · 28,5 s »), compteur de secondes en bas à droite, dernière étiquette en jaune. Usage inchangé.
- Testé : américaine 25,1 s | Norra 28,5 s | V6_boite 34,7 s → 34,7 s, 29 s de calcul.

## 17/12/2026 : comparatif « concurrent | première version | dernière version » (11 pubs du châle corrigées, sans « Noël »)
- Demande de l'élève pour une vidéo corrigée : la comparaison entière côte à côte (concurrent(s), première version livrée, dernière version), pas des extraits du passage changé.
- `comparer.sh` marche avec plus de 3 vidéos (boucle sur les paires) : testé avec 3 concurrents + 2 versions (5 colonnes) et 1 ou 2 concurrents + 2 versions. Usage : `bash comparer.sh comp.mp4 "SNOWPAL" sp.mp4 "ALYSSA" al.mp4 "PREMIÈRE VERSION" v1.mp4 "DERNIÈRE VERSION" v3.mp4`.

## 17/12/2026 : video_problemes.py v1 (11 pubs du châle face à 5 règles)
- Demande de l'élève : « tu prends des extraits dans chaque vidéo [qui ne respectent pas] les 5 règles, une vidéo par vidéo ». Règles : décor de Noël, boîte / prêt à offrir, couleurs vendues seulement, aucune autre marque, fin « avec ou sans batterie ».
- Repérage : planche 1 image/seconde de chaque vidéo finie (6 colonnes, 216x384), regardée image par image, puis gros plans des marques douteuses. Trouvé : boîtes « Cozyhug » (vidéo 9, 0-2 s), sac Louis Vuitton (vidéo 30, 16-19 s), boîte d'une autre marque avec un châle à capuche dessiné (vidéo 7, 17 s), châle rose pendant toute la vidéo 9.
- Sortie : 15 à 27 s par vidéo (fiche 4 s + passages de 2 à 5 s). Testé depuis le dépôt sur la vidéo 9 : même fichier qu'avec le script de travail.
