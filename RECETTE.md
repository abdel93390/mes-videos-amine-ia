# Recette pas à pas d'une pub traduite (vérifiée sur MYBEET → Betalia, 27-28/11/2026)

À suivre dans l'ordre, pour chaque vidéo. Les règles de l'élève (MES-REGLES.md) passent avant ; les outils sont dans `outils/` (lire leur `LISEZMOI.md`).
Résultat obtenu sur MYBEET (pub polonaise 3D de 8 min 23, 360x640) : version française en 1080x1920, image améliorée par IA (3 fois plus de détails que l'original), sous-titres karaoké, produit de l'élève, version courte, couvertures, comparaison ; 0 crédit Vmake.

## 0. Avant tout
- Vérifier l'installation (consigne du formateur) et relire MES-REGLES.md.
- **Qualité de la source, à CHAQUE vidéo reçue (demande de l'élève, 29/11/2026)** : lire sa taille (`ffprobe`) et, dans la première réponse, avant tout calcul, lui écrire : « Envoie-moi la meilleure qualité possible : en HD (1080x1920, ou au moins 720x1280), pas en SD. » Lui dire la taille reçue. Si c'est de la SD (360x640, 480x854…), attendre la version HD. On ne continue avec la SD que s'il confirme qu'il n'y a pas mieux.
- Regarder la vidéo gratuitement (grille d'images `ffmpeg … tile`) : sujet, langue, durée, style des sous-titres, logos, flacons, textes à l'écran.
- Sujets refusés par l'élève : problèmes d'érection → le dire en une ligne et ne rien lancer.
- Vidéo de plus de 90 s : l'annoncer (temps, coûts). Vmake : jamais par défaut (2 crédits/s = 1 000 crédits pour 8 min).
- Longs calculs : toujours en tâche de fond suivie avec un long délai (2 h), jamais avec `&` ; un seul gros calcul à la fois ; enchaîner les étapes dans une seule commande de fond qui attend la fin de la précédente.

## 1. Brief et produit
- Demander en une seule question : langue, marque/produit, offre, fond sonore, promesses santé (fidèles ou adoucies).
- Fiche et photos du produit : `outils/photos-produit/recuperer.py <lien Shopify>` ; lire la description et TOUTES les photos (sur Betalia, une photo disait « obtenu à basse température » : argument gardé).
- Lister les arguments de la source faux pour son produit (« pressé à froid », dosage…) et lui demander avant de les changer.

## 2. Test gratuit (vidéo longue) : voix d'origine + sous-titres français
- Transcription : `ADCLONER_DEMUCS=local python3 amine/scripts/analyse.py <vidéo> travail/<REF> --langue <xx>`.
- Whisper saute des passages et invente des phrases (« Dziękuje za oglądanie ») : relire les sous-titres d'origine à l'écran sur une planche d'images **exactes** (lues avec `lire_images`, pas `ffmpeg -ss … fps=` qui décalait de 1,5 s).
- `traduction.json` (morceaux horodatés) → `outils/bandeau-blanc/detecter.py` puis `bandeau.py --traduction` → `rendu.py` avec `full.wav` comme `mix.wav` → envoyer à l'élève.

## 3. Séparation voix / musique
- Sur la machine (`outils/voix-gratuite/`) ; si Replicate : envoi par `curl`, sortie **mp3 320k** (la sortie wav reste bloquée), voir MES-REGLES.md.
- Demander : garder ou retirer le fond sonore (sur MYBEET : retiré, voix seule).

## 4. Script français
- Adapter (pas traduire) : phrases courtes, chiffres du pays (tension « vingt-deux, treize »), téléphone d'urgence montré à l'image (112 gardé car affiché), noms adaptés (Zbyszek → Robert), produit et offre de l'élève.
- Envoyer le script numéroté à l'élève et attendre son « ok » avant toute voix payante ; signaler les phrases trop fortes pour Meta.

## 5. Voix
- Choix sur un extrait de 15-30 s de SA vidéo par voix (clone d'abord, sinon voix proches ; gratuit d'abord : voix A/B).
- Mesurer le débit sur l'extrait : le clone parlait plus vite que le narrateur polonais lent → `vitesse` 0,9 sur toutes les lignes AVANT de tout générer.
- Phrases trop longues (> 1,10) ou trous de voix > 1 s : **réécrire le texte** (jamais accélérer). Éviter « … », « ? » et les longues listes à virgules : ElevenLabs y fait de longues pauses (7 s pour une phrase de 53 caractères).
- Après la génération : `outils/voix-expressives/ecoute_langue.py` (réécoute sans imposer la langue) ; toute réplique « en anglais » ou mal dite : d'abord une autre prise déjà payée de la même voix.
- **Relire toute la liste des phrases avant le mixage** : après une fusion, les numéros décalent (sur MYBEET, une phrase a été remplacée par erreur et dite deux fois). Corriger une phrase en vérifiant son ancien texte.
- `enchainer.py` : remettre d'abord les débuts d'origine (garder un `debuts_source.json`) ; retard maximal < 0,6-0,9 s.
- Supprimer le clone dès les phrases générées ; pour une correction, recloner (gratuit) et ne régénérer que les phrases changées.
- Voix « dans la pièce » (écho du lieu de chaque scène, `outils/son/piece.py`) : proposer un essai de 15 s actuel / léger / marqué, mis au même volume (MB1470 : léger choisi).

## 6. Images : textes et produit
- Sous-titres d'origine : effaceur gratuit (`outils/effaceur/`) ou bandeau blanc (`outils/bandeau-blanc/`) ; pas de bandeau sur les écrans titres noirs (`--sans`).
- Post-it, badges jaunes, écrans titres : `outils/textes-ecran/` ; texte trop petit (< 8 px) ou trop penché : l'effacer et/ou remplacer le plan par les images voisines (`rendu.remplacements`, `aller_retour`).
- Plan de fin : si le flacon refait reste flou ou petit, proposer la photo nette du produit de l'élève sur tout le plan (`outils/textes-ecran/plan_fin_photo.py`) ; choix de l'élève sur MYBEET.
- Flacon concurrent bien visible : garder SON flacon, effacer SES informations et poser celles de l'élève (`outils/photos-produit/etiquette-reelle/`), jamais une étiquette collée à plat.
- Produit concurrent : photos de l'élève (`outils/photos-produit/inserer.py`), recadrage vertical avec zoom lent ; plans où le flacon passe dans la main : images voisines sans flacon.
- Pot concurrent tenu en main sur beaucoup de plans (MYB3, 14 plans) : `outils/etiquette/` colle l'étiquette de l'élève (photo de sa fiche) sur le pot en suivant ses mouvements, en 1080 ; pots qui tournent : étiquette rose unie ; boutons « Kup teraz » → « Commander ». Le lancer AVANT l'effaceur, sur la base 1080 : l'effaceur ne repasse alors plus sur l'étiquette (sinon taches sur « 60 gélules », « 100 % végan »). Regarder aussi les micro-plans (5 images) autour des coupes.

## 7. Qualité : IA de netteté + rendu 1080
- `outils/ia-nettete/agrandir.py` sur la base vidéo (Real-ESRGAN général, bfloat16 : 0,5 s/image, 1 h 48 pour 8 min) — par défaut, sans le redemander.
- `outils/rendu-1080/passer_en_1080.py`, photos produit en 1080 natif, `bandeau.py --echelle 3 --karaoke 216,27,96` (mot dit en couleur), badges et écrans titres avec `--echelle 3`.
- Sous-titres d'origine effacés (fond réel) et pas de bandeau : finir en UNE passe avec `outils/rendu-1080/finir_karaoke.py` (karaoké à ombre, accroche, coupe du début, son, compression unique) au lieu de rendu.py.
- Même cas, mais sous-titres courts en mode « mots » (4 mots, MB1470) : `outils/sous-titres-karaoke/karaoke.py` puis `rendu_memoire.py` (finir_karaoke.py ne prend que le mode « phrase ») ; mot dit en jaune sur les plans à fond rose.
- Sous-titres d'origine effacés (pas de bandeau) et karaoké voulu : `outils/rendu-1080/karaoke_sans_bandeau.py` (texte blanc à ombre, mot dit en rose).
- **Rendu avec `outils/rendu-1080/rendu_memoire.py`** (rendu.py seul monte à 13 Go et se fait couper sans message), puis `cp cues_final.json cues.json` et `controle.py`.
- Une seule compression (crf 20) : environ 300 Mo pour 8 min, envoyés dans la conversation.
- Couleurs : proposer une image avant / léger / marqué (contraste, vibrance, chaleur), jamais sur les plans photos du produit (MB1470 : léger choisi).
- Accroche écrite pendant les secondes sans parole du début et offre écrite à la fin (bulles aux couleurs de la marque, offre et garantie vérifiées sur la page produit) : maquettes d'abord.

## 8. Vérification avant d'envoyer
- `outils/rendu-1080/verifier.py` : netteté de chaque seconde contre l'original (variance du laplacien, version ramenée à la taille d'origine, bandeau exclu) ; recherche de lettres d'origine hors du bandeau.
- Planches « original | traduit » plan par plan (image du milieu de chaque plan), gros plans à taille réelle (visages, texte, flacon, badges).
- Réécouter (Whisper) chaque passage corrigé dans la vidéo finale, pas seulement la phrase seule.
- Ne rien envoyer tant qu'un défaut connu reste ; dire franchement à l'élève toute erreur trouvée après coup.

## 9. Livraison (dans la conversation)
- La vidéo complète + une vidéo comparative « CONCURRENT | NOTRE VERSION » (`outils/rendu-1080/comparer.sh`).
- Juste avant l'envoi : son au niveau des réseaux, `outils/son/niveau.sh` (-14 LUFS, image non recompressée).
- Proposer : version courte 60-90 s (`version_courte.py`, coupée entre deux phrases), 2-3 accroches différentes, couvertures 9:16 et 4:5 (`couverture.py`), version « sûre » pour Meta.
- Bilan : crédits consommés par service, problèmes rencontrés (dans `fiche.json` → `bilan`).

## 10. Ranger tout de suite
Chaque outil, réglage ou piège trouvé : dans `outils/<nom>/` (LISEZMOI, JOURNAL, testé depuis le dépôt) ou dans MES-REGLES.md, enregistré directement sur `main`, puis le dire à l'élève en une ligne. Jamais dans un dossier temporaire.

## Produit tenu en main par un personnage (méthode validée par l'élève, MYB3 29/11/2026)
1. Envoyer à l'élève, dans un zip, une image propre (base IA, sans sous-titres) de chaque plan où on voit le produit, numérotée, + la photo de son produit + le texte à coller dans ChatGPT (« recrée à l'identique… remplace seulement le pot »).
2. Il les refait dans ChatGPT (son abonnement) et renvoie le zip.
3. `outils/photos-produit/images_sur_plans.py` : chaque image sur son plan, plein écran, léger zoom ; puis `rendu_memoire.py` et la comparaison.
4. Pour que le personnage bouge : image ChatGPT → Kie `kling/v2-1-standard` (image vers vidéo, 5 s, 50 crédits), consigne « subtle natural motion… the jar stays almost still… label stays sharp » + negative « jar rotation, distorted text » : clin d'œil et tête qui bougent, étiquette nette (MYB3 68 s, validé). Garder le début du clip, passé à 30 i/s et en 1080, puis `outils/photos-produit/inserer_clip.py`. Image d'entrée publiée dans `kie/` du dépôt (adresse publique). Clé Kie : secret réseau de l'environnement « Amine », sans liste blanche d'IP.
5. **Mieux et moins cher (MYB3, 29/11/2026) : Higgsfield de l'élève, branché comme connecteur** (outils `mcp__Higgsfield__*`, crédits de son abonnement « lite », 110/mois). Modèle `kling_o3_flf` (Kling 3.0 Omni Frames), `mode: pro`, `duration: 3`, `sound: off`, `aspect_ratio: 9:16`, image ChatGPT en `start_image` : **3,75 crédits le plan**, sortie 1080x1916 à 24 i/s, prête en 1 à 3 min. Envoi des images : `media_upload` (plusieurs fichiers), `curl -X PUT` avec les en-têtes `Content-Type` ET `If-None-Match: *`, puis `media_confirm` ; plans lancés par `generate_video_batch` (par 12 max ; un refus « Out of credits » sur une partie du lot peut être passager : relancer seulement les refusés), suivis par `jobs_wait`. Coût annoncé avant, accord de l'élève (« les crédits sont précieux » : ne jamais relancer un plan sans son accord).
6. **Contrôle « aucun raté » (exigé par l'élève)** : sur CHAQUE clip, planche en gros plan de l'étiquette toutes les 3 images sur la partie utilisée (`outils/photos-produit/verif_zone.py`), comparée à la photo du produit (badge « 100 % Végane » ROSE, petit texte lisible). Défauts vus sur 14 clips : petit texte qui se déforme quand le pot bouge ou grossit, badge devenu vert, yeux qui deviennent des trous noirs. Corrections gratuites, dans l'ordre : (a) ne garder que le début propre du clip (`inserer_clips.py`, `clip:a-b:K`, aller-retour) — pas d'aller-retour s'il y a des confettis (ils remonteraient) ; (b) pot qui bouge peu : recoller l'étiquette nette de l'image ChatGPT, suivie image par image (`coller_etiquette.py`, suivi affine ECC, corrélation ≥ 0,9) ; pot posé immobile : coller la zone fixe de l'image ChatGPT ; (c) sinon garder l'image fixe avec léger zoom. Bilan MYB3 : 10 plans animés propres (dont 68 s recollé), 5 gardés fixes (pot levé vers la caméra, saut avec 2 pots, pot contre la joue, 2 pots qui basculent, badge vert).
À proposer dès le diagnostic. Écartés : collage d'étiquette sur un pot qui bouge (« mal fait », « flou »), Kie nano-banana (texte de l'étiquette mal recopié, 4 crédits), Kie Kling 2.1 standard (texte déformé quand le pot bouge, 50,5 crédits pour 5 s).

## Reprendre une vidéo déjà livrée (sans la source propre) — 01/12/2026
- Pot avec une étiquette collée floue, coupée ou à moitié concurrente : `outils/photos-produit/reetiqueter_pot.py` (étiquette Betalia fabriquée, plans fixes / pot qui entre / pot tenu, fondus, main devant, sous-titres redessinés). Exemples : `exemples/FB1464/` (grand pot sur tableau noir), `exemples/MB1470/` (petit pot sur une table, image douce : options couleur d'après le bouchon, courbure, douceur).
- Titres d'origine qui apparaissent en fondu avant le titre français (« DZIEŃ 30 » puis « JOUR 30 ») : `outils/textes-ecran/titre_fondu.py` refait tout le titre (fondu compris) et efface les restes autour des lettres sans toucher au décor coloré.
- Garder le débit vidéo de la version d'origine (`--maxrate`), sinon le fichier dépasse 100 Mo et ne passe pas sur GitHub.

## Erreurs déjà faites (à ne pas refaire)
- MYB3 (29/11/2026) : 48 h passées à coller l'étiquette de l'élève sur un pot tenu par un squelette qui bouge (étiquette « mal faite », « floue », « on ne voit même pas le produit »). Ce que l'élève a gardé : SA photo du produit en plein écran à la place des gros plans du pot (`outils/photos-produit/photo_plein_ecran.py`, zoom lent, sous-titres descendus sous le pot). Pour un pot concurrent qui bouge : proposer d'ABORD ça (quelques minutes), et demander à l'élève sa meilleure photo du produit.
- Étiquette du produit qui tremble ou saute sur le flacon (repérée image par image, doigts mêlés au rose) : lisser la position quand le flacon est posé, se caler sur le bas de l'étiquette quand une main le tient (`outils/photos-produit/JOURNAL.md`, 29/11/2026).
- Base de l'IA de netteté prise sur la vidéo effacée ENTIÈRE (`clean_vmake.mp4`) : l'effaceur se trompe aussi hors des sous-titres (pulls à motifs, MB1470 : 235 images abîmées sans texte, « flous » vus par l'élève). Avant l'IA : remettre l'image d'origine partout hors des vrais sous-titres (boîtes de `outils/bandeau-blanc/detecter.py`, élargies de 10-12 px).
- Étiquette du produit collée « à plat » et d'une autre couleur que la scène, doigts recouverts : l'élève l'a vu tout de suite (« c'est très mal fait »). Utiliser `outils/etiquette/pots_v3.py` et comparer chaque plan à l'original, en grand, AVANT d'envoyer.
- Phrase de voix refaite (MYB3, phrase 6) sans relancer `karaoke_sans_bandeau.py` (ou `bandeau.py`) : les sous-titres karaoké gardaient l'ancien texte. Après TOUTE phrase refaite : `mix.py`, puis le script des sous-titres, puis le rendu. `controle.py` le trahit par un sous-titre de l'ancien texte dans ses alertes.
- `controle.py` prend la dernière vidéo `<REF>_*_v*.mp4` du dossier par ordre alphabétique : une comparaison ou une variante rangée à côté est contrôlée à la place de la vidéo finale (« dimensions 1080x960 »). Ranger les variantes dans un sous-dossier `livraison/`.
- Variantes (accroches, version sûre) laissées dans `travail/<REF>/` sous le nom `<REF>_..._vNN_xxx.mp4` : `controle.py` prend le DERNIER fichier par ordre alphabétique et a contrôlé la version sûre au lieu de la principale (MB1470). Ranger les variantes dans `travail/<REF>/variantes/`.
- Texte d'origine écrit sur un OBJET (feuille tendue par le médecin : « POMIAR CIŚNIENIA », MYBEET 1435027404874910) : passé inaperçu
  en v01 et v02, vu seulement à la vérification plan par plan de la v03. Regarder en gros plan chaque papier, écran, panneau, emballage ;
  s'il bouge : `outils/textes-ecran/texte_suivi.py` (texte français qui suit l'objet), puis `finir_karaoke.py --inserer`.
- Textes d'origine qui apparaissent et disparaissent en FONDU (« DZIEŃ 14 » sur MYBEET 1435027404874910) : le repérage du blanc ne voit plus
  le texte assombri, qui restait visible en polonais 0,5 s à chaque bord. Toujours regarder les images de chaque fondu (bande de 25 images
  avant et après) ; correction : masque des lettres pris sur une image où elles sont bien blanches, niveau du fondu mesuré sur ce masque,
  remplissage, texte français écrit au même niveau de fondu.
- Heure annoncée en UTC au lieu de l'heure de Paris (UTC+1 en hiver).
- Une phrase de voix remplacée par erreur (décalage de numéros) : relire la liste avant le mixage.
- Bandeau affiché sur les écrans titres noirs.
- Recompression à 98 Mo : 15 % de netteté perdue.
- Rendu 1080 coupé faute de mémoire ; version courte coupée faute de mémoire (trim de toute la vidéo) : outils corrigés.
- Couverture : cadre du titre transparent, le sous-titre de la vidéo se voyait à travers.
