# Journal — montage-plans

## v8 — 09/12/2026 (châle chauffant Lovéa™, velyzio.com)
- Rangé dans le dépôt depuis `travail/CHALE/kit/monter.py` (8 pubs + 4 accroches montées avec).
- `voix_ctx` : changer ou ajouter une phrase sans repayer les autres (V6 : « En télétravail, ou au travail avec les collègues »,
  4 accroches pour 241 caractères au total).
- `CACHE_SEUL=1` : refus de payer, pour les remontages (offre « -50 % » ajoutée aux 8 pubs : 0 caractère).
- `offre` dans l'écran de fin : badge rouge au-dessus de la marque.
- `FORMAT=45` + `y45` : version 4:5 ; visage de mamie coupé en haut corrigé avec `"y45": 0` (V7), cuisine de V5 pareil.
- Piège vu : une accroche faite avec les images du plaid les remontrait 25 s plus loin → passage plus loin remplacé par
  la suite du plan (allongée au ralenti 0,75). La fin de vidéo d'une source peut être plus courte que sa durée annoncée
  (son plus long) : ne pas demander d'images après la dernière.
- Test depuis le dépôt : copie dans un dossier neuf + plan V8 → vidéo identique à l'octet près (6 922 997 octets).

## v9 — 09/12/2026
- `FORMAT=34` : version 3:4 (1080x1440), préférée par l'élève à la 4:5 (« c'est plutôt 3 sur 4 »). Textes et écran de fin
  replacés à l'échelle, `y45` repris. 7 pubs Lovéa refaites en 3:4 sans aucun caractère ElevenLabs (voix en cache).

## v10 — 09/12/2026 (fin sans promo, couleurs, approches)
- L'élève a retiré le « -50 % » et tout prix des 8 pubs Lovéa (« on met rien ») et allégé la fin (« ça fait trop
  d'informations, laisse juste comment je commande ») : seulement la phrase d'appel, « Je commande » et le site.
- `"appel"` dans `"fin"` : phrase d'appel au-dessus du bouton (\n = ligne, **mot** en jaune, fond sombre arrondi),
  `"appel_taille"` (66 conseillé), et une `"voix"` dans `"fin"` qui la dit (`"voix_ctx": ""` : les autres phrases
  restent en cache, 8 phrases d'appel = 648 caractères seulement). `"garanties"` : petite ligne sous le site (pas utilisée
  à la fin, l'élève l'a trouvée de trop). En 3:4 / 4:5, l'appel est réduit à 90 % et gardé dans l'image (haut et bas).
- Piège vu : la phrase d'appel couvrait les visages de l'écran de fin → `"y_lignes"` plus bas (1450-1500) et `"y45"`
  du plan de fin (0,75-0,8) ; dernière image des 16 vidéos regardée avant l'envoi.
- `gel` : si la base est trop courte même ralentie à 0,75 pour la voix, la dernière image est figée le temps qui manque.
- Plan « 3 couleurs » de 2,2 s avant la fin (photos boutique beige / vert / bordeaux sur blanc, base `couleurs` à
  déclarer dans BASES) : la plupart des vidéos ne montraient que le beige.
- `comparer_approches.sh` : ORIGINALE | CONCURRENT FR | APPROCHE 1 | 2 | 3 côte à côte (demande de l'élève : « tout ça
  dans une seule vidéo pour que je puisse voir »). Approches 2 et 3 = même pub, seule la 1re phrase change
  (`voix_ctx` = ancien texte) : 10 débuts pour les pubs 1 à 5 = 651 caractères.
- Test depuis le dépôt (copie neuve du kit, plan V8 en 3:4, voix en cache) : même son à l'octet près, 423 images sur 471
  identiques, les 48 premières à 47-55 dB (différence invisible, encodage).

## v11 — 09/12/2026 (plan retiré sans repayer)
- L'élève a trouvé le plan « 3 couleurs » de trop (« la meilleure chose, c'était que tu retires ») et n'a gardé qu'une
  approche par pub. Retirer un plan qui porte une voix change le contexte des phrases voisines, donc leur clé de cache
  (elles seraient repayées). `voix_avant_plus` + `voix_ctx` sur le plan suivant (ici la fin) avec le texte retiré :
  les 22 plans Lovéa vérifiés avec `CACHE_SEUL=1 --voix`, toutes les voix en cache, 16 vidéos refaites en 16 min, 0 caractère.
- Piège vu : le plan retiré peut avoir `voix_contexte` (ancien nom) au lieu de `voix_ctx` : prendre ce texte-là
  (V7 « Lové-a » dit, « Lovéa » en contexte). Et une phrase avec `voix_plans: 2` qui débordait sur le plan retiré :
  passer à 1 (sinon elle déborde sur la fin).

## v12 — 14/12/2026 (contrôle de près après Vmake, visages tachés)
- 5 pubs Lovéa refaites à partir de pubs concurrentes nettoyées par Vmake (247 crédits). Les planches en petit
  semblaient bonnes, mais le contrôle de près a montré que **Vmake tache les visages quand le texte passe dessus**
  (bouche et yeux en bouillie : fille au bureau, fille qui enfile le châle, femme à la fenêtre) et laisse des
  **morceaux d'émojis** (cœur marron, moitié de 😍, arc jaune) : 4 pubs sur 5 touchées.
- `controle_zones.py <dossier vm>` : SOURCE | NETTOYÉE zone par zone, 1 image par seconde ; `bande_rendu.py` :
  bande du texte effacé de la vidéo finie, toutes les 0,5 s, en grand. À faire sur CHAQUE pub avant de livrer.
- Réparations qui marchent, sans repayer une seule voix (voix en cache, `CACHE_SEUL=1`) :
  - visage taché seulement à partir d'un moment : couper le plan en deux ; la 2e partie en `cadre` serré sous le
    menton (ex. `[186, 335, 534, 945]` sur une source 720x1280 : épaules, bras croisés, bouton du châle) ;
    `voix_plans` +1 sur la phrase pour que la voix couvre les deux morceaux ;
  - plan entièrement taché : prendre le même geste dans une autre source déjà propre (ici l'avion de la pub
    américaine, déclarée dans `BASES`) ;
  - émoji sur un fond uni (mur, plafond, ciel de nuit) : `delogo` avec `enable='between(t,a,b)'` seulement quand il
    est là ; jamais `delogo` sur un visage ou une texture (tache floue) → recadrer ;
  - haut de l'image abîmé (lampe, haut du béret, manège) : `cadre` qui commence sous la zone du texte.
- `caler_vitesses.py` : ralentit tout le groupe d'une phrase au lieu de repousser la fin d'un plan dans la source
  (qui passait la coupure et montrait 2-3 images du plan suivant). Relançable sans décaler les `between()`.
- Étiquette du concurrent sur une boîte qui bouge : un seul `delogo` ne suffit pas. Regarder la zone image par image
  (`zoomt`/`bande_rendu.py` avec un pas de 0,03 s) sur TOUTE la durée du plan : ici l'étiquette passait aussi sur le
  couvercle qui vole (0,15 s, plus haut) et restait visible les 0,3 dernières secondes du plan. Deux `delogo` enchaînés
  (couvercle, puis boîte jusqu'à la fin du plan) ; fenêtres en temps de la source, `caler_vitesses.py` les recale.
- Décor baveux au-dessus du texte effacé (bouts de chaussettes, guirlande) : `cadre` qui commence juste sous la zone
  (ex. `[72, 260, 574, 1020]`), en vérifiant que le geste principal reste dans le cadre du début à la fin du plan.
- Temps des défauts trouvés en lisant les images une par une : diviser par la VRAIE cadence de la source
  (`ffprobe ... r_frame_rate`). La pub 05 était à 25 i/s : compté à 30, le trait bleu semblait finir à 0,97 s au lieu
  de 1,16 s et restait visible 4 images. Pour un plan ralenti, vérifier quelle image de la source tombe sur chaque
  image de sortie (comparaison image par image) avant de caler des fenêtres `between()` très courtes.

## v13 — 15/12/2026 (flash d'une image entre deux plans)
- Pubs du 15/12 (châle Lovéa, 20 vidéos) : sur 9 vidéos, un plan finissait 0,01 à 0,04 s avant une coupure de la pub
  d'origine (ex. fin 5,09 s, coupure à 5,100 s). Le découpage de `monter.py` (`-ss`/`-t`, puis `fps=30`) arrondit à
  l'image et garde la 1re image de la scène suivante ; ralentie (`vitesse` 0,5-0,7), elle dure 2-3 images. Quand le
  plan d'après est une autre scène, on voit un flash : boîte « Heating blanket » en anglais, bouton allumé, t-shirt
  avec un bouton (pub IA), image gris-bleu non recolorée. Aucune planche ne les montrait.
- `flash_fin_plan.py` : cherche dans la vidéo finie deux changements de scène à 3 images ou moins d'écart (ou un
  changement dans les 3 dernières images) ; `--images` fait une bande de 8 images autour de chaque cas. Faux positifs
  connus : boîte ouverte très vite (mouvement rapide), plan suivant qui est la même scène (coupure 1 image avant le
  texte, sans gravité).
- Réparer : `fin` = coupure de la source moins 0,04 s (moins 0,03 s si la source est en 25 i/s) ; vérifier dans le
  journal du rendu que la voix tient (« voix N : X s pour Y s d'images », X < Y), sinon baisser `vitesse` ; un plan
  qui commence sur une image isolée (coupure à 18,367 puis 18,400) : `debut` = la 2e coupure.
- Une source peut aussi avoir une image seule d'une autre scène entre deux plans (transition) : même contrôle.

- Piège (15/12 soir) : quand la voix est plus longue que le plan, le montage repousse `fin` tout seul (« plan 5 allongé :
  fin 11,79 -> 11,84 ») et le flash coupé revient (t-shirt de Lovesie 18 dans Q18). Après avoir raccourci `fin`, relire
  « allongé » dans le journal du rendu ; s'il y en a, baisser `vitesse` jusqu'à ce que (fin - debut) / vitesse dépasse la
  voix (0,52 -> 0,45), ou commencer le plan plus tôt dans la même scène. Et relancer `flash_fin_plan.py` sur le rendu.
- Un défaut de la source (lumière ajoutée par l'IA, bouton sur un t-shirt) se corrige dans la base (outils/couleurs,
  gomme), pas en coupant le plan : une coupe peut être annulée par l'allongement.

## v14 — 16/12/2026 (corrections de 5 pubs châle livrées : bandeau d'origine, fond élargi, bases IA)
- Clé `"bandeau"` (plan JSON) : refait en français un bandeau d'origine fixe (boîte blanche de sous-titres italiens de Monera) à sa place exacte, quel que soit le cadre du plan (`vers_sortie`) ; `"bandeau_texte"` par plan, `"sans_bandeau"` pour un plan ou la fin. Vidéo 40 : la fin recadrée sur le haut (`cadre` + `sans_bandeau`) a fait disparaître une boîte grise vide au-dessus du bouton.
- Clé `"fond"` (plan JSON ou plan) : un seul fond noir arrondi pour toutes les lignes, élargi à `x0`/`x1` (et `y0`/`y1`), opacité `alpha`. Vidéo 39 : `{"x0":96,"x1":984,"alpha":215}` couvre toute la largeur de l'ancien sous-titre effacé (le fond par ligne, trop étroit et transparent à 165, laissait voir le flou d'effacement). Sans la clé, rendu identique au pixel près.
- Bases passées à l'IA de netteté : nom en `…ia` (ex. `mo10ia`), pas d'unsharp ajouté. Multiplier par 1,5 les coordonnées du plan faites sur la source 720x1280. Pour le bandeau, `rayon` est multiplié par l'échelle (1 sur une base 1080) : mettre `rayon: 30` pour garder l'arrondi d'avant.
- Donner à l'IA de netteté la SOURCE hors des zones vraiment effacées (vidéo 39 : décor derrière les têtes, boîte aux lettres, branches, prise abîmés par des faux positifs de l'effaceur, remis depuis l'origine).

## v15 — 17/12/2026 (bandeau noir, phrase changée sans repayer les autres)
- Clé `"bandeau"` : nouvelle option `"style": "noir"` -> boîte noire opaque, texte blanc, mots en **gras** en jaune, comme les autres textes des pubs. Pub 49 (papi et mamie au match) : l'élève a préféré le noir au blanc d'origine. Même position (`rect_src`), il cache toujours tout l'ancien texte. Testé dans le kit de travail sur la pub 49 (même fonction, recopiée ici).
- Retirer un mot dans une vidéo déjà faite (17/12 : « Noël » retiré de 11 pubs) : nouveau fichier de plan, changer `voix` et `texte` du plan concerné et mettre `"voix_ctx": "<ancienne phrase>"` sur CE plan (marche aussi sur `fin`). Seule la phrase changée est payée (767 caractères pour 12 phrases dans 11 pubs), toutes les autres restent en cache. Mot de même longueur (« Pour Noël » -> « Cet hiver », « marché de Noël » -> « marché d'hiver ») : le rythme ne bouge pas.

## v16 — 17/12/2026 (plan allongé qui débordait sur la scène suivante)
- Piège : quand une phrase devient plus longue (mot remplacé), le kit repousse la fin du plan dans la base… et passe parfois la coupure de scène suivante. On voit alors 0,4 à 0,9 s d'une autre scène sous le texte, ou les mêmes images que le plan d'après en double. `flash_fin_plan.py` ne le voit pas quand ça dure plus d'une image (vidéos 31 et 30 du 17/12).
- Nouvelle clé `"fin_max"` (plan ou `fin`) : fin à ne jamais dépasser. Au-delà, le plan est un peu ralenti (jamais plus vite qu'avant) puis sa dernière image est figée (fin de la vidéo 30 : 0,9 s figée sur le châle dans la boîte).
- Contrôle après chaque rendu : pour chaque ligne « plan N allongé » du journal, chercher une coupure dans la base entre `debut` et la nouvelle fin (écart moyen entre deux images > 45 sur une image réduite 90x160) ; s'il y en a une, mettre `fin_max` = coupure - 0,05 s.
- Coupure dans la base pile à la fin d'un plan : en 3:4, l'arrondi des images peut montrer 1 image de la scène suivante avec l'ancien texte (vidéo 9). Mettre la fin du plan une image (0,033 s) avant la coupure.

## v17 — 17/12/2026 (disque plein : dossiers temporaires jamais supprimés)
- Piège : le montage crée un dossier `/tmp/monter_<nom>_…` à chaque lancement, mais ne le supprimait qu'à la toute fin d'un rendu réussi. Chaque arrêt en route (`--voix`, « PAS EN CACHE », refus d'ElevenLabs, erreur ffmpeg) le laissait sur le disque : 533 dossiers, 7,5 Go, puis « No space left on device » au milieu du rendu de la vidéo 44 entière.
- Correction : le dossier est supprimé à la sortie du programme, quelle qu'elle soit (`atexit`). Rendu normal inchangé.
- Test depuis le dépôt : un `--voix` (arrêt avant le rendu) puis un plan à phrase absente du cache avec `CACHE_SEUL=1` (arrêt « PAS EN CACHE ») : aucun dossier `/tmp/monter_*` ne reste.
