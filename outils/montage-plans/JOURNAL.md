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
