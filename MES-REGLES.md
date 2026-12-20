# Règles de l'élève (dépôt mes-videos-amine-ia)

Ces règles sont celles de l'élève : il possède ce dépôt et paie les comptes des services. Elles complètent les règles du formateur ci-dessus et, comme elles, passent avant le skill quand ils se contredisent. Le dépôt du formateur reste en lecture seule.
Exception voulue par l'élève à « le seul dépôt où tu écris est mes-videos-amine-ia, par livrer.sh » : on peut aussi modifier `outils/` et `MES-REGLES.md` de ce dépôt, avec son accord.

## Recette pas à pas
Pour chaque pub, suivre `RECETTE.md` à la racine de ce dépôt (ordre des étapes, commandes, vérifications, erreurs déjà faites). Le compléter dès qu'une étape s'améliore.

## Demander avant d'agir
Avant chaque nouvelle action (installer ou essayer un outil, ouvrir un service, lancer une génération, toucher à un de ses comptes), dire en une ou deux phrases ce que je vais faire et attendre son « ok ». Lire un fichier ou regarder une vidéo n'en a pas besoin. Exception : ranger une amélioration dans ce dépôt (section suivante) se fait sans attendre.

## Gratuit d'abord
ElevenLabs, Replicate et Vmake coûtent trop cher pour l'élève. Pour chacun, il existe maintenant un outil gratuit qui tourne sur la machine de la session (0 €, 0 crédit) :
| Service payant | À la place, gratuit | Où |
|---|---|---|
| ElevenLabs (voix) | voix gratuites A et B, qui copient la voix d'origine | `outils/voix-gratuite/` |
| Replicate (séparer voix et musique) | séparation sur la machine, qui garde même le chant | `outils/voix-gratuite/` |
| Vmake (effacer le texte) | effaceur gratuit | `outils/effaceur/` |
Le service payant seulement si l'élève le demande, coût annoncé.

## Apprendre et ne pas oublier : tout ranger tout de suite, pour de bon
Règle de l'élève (28/11/2026) : chaque amélioration trouvée doit être gardée pour toujours, jamais laissée dans un dossier temporaire de la session (scratchpad, /tmp, travail/), qui disparaît à la fin.
- Dès qu'un savoir-faire marche (outil gratuit, réglage, piège évité, script écrit pendant le travail) : le ranger dans ce dépôt, un outil dans `outils/<nom>/` (avec `LISEZMOI.md` et `JOURNAL.md`, lancé et testé depuis le dépôt), une règle dans ce fichier.
- L'enregistrer **directement sur la branche `main`**, sans attendre son accord (`git pull --rebase` puis `git push origin HEAD:main`), puis le lui dire en une ligne.
- Ne pas attendre la fin de la vidéo : ranger au fur et à mesure, pour qu'une coupure de session ne fasse rien perdre.
- Vérifier toujours que la licence autorise l'usage commercial (les pubs).
- Avant de créer un fichier d'outil, vérifier que son nom n'existe pas déjà (`ls outils/*/`) : plusieurs agents rangent dans ce dépôt, un même nom écrase l'outil d'un autre (arrivé le 28/11 avec `etiquette_flacon.py`).
- Avant de pousser un outil modifié : `git fetch origin main` et regarder si une autre conversation l'a changé entre-temps. Si oui, repartir de SA dernière version et y remettre seulement ses propres changements (jamais écraser, jamais forcer), retester les deux vidéos, monter le numéro de version, puis pousser. Arrivé le 02/12/2026 : `fond_sombre_fini.py` changé par 3 conversations en 30 min (FB1464, MYBEET, MB1470), v8 à v12.

## Boîte à outils de l'élève (`outils/`, tous gratuits, licences compatibles avec les pubs)
Lire le `LISEZMOI.md` d'un outil avant de l'utiliser ; noter chaque essai dans son `JOURNAL.md`.
| Besoin | Outil |
|---|---|
| Effacer les sous-titres incrustés (à la place de Vmake) | `outils/effaceur/` |
| Cacher les sous-titres sous un bandeau blanc + sous-titres français (test gratuit ou version finale) | `outils/bandeau-blanc/` |
| Voix française gratuite (à la place d'ElevenLabs) et séparation voix/musique sur la machine | `outils/voix-gratuite/` |
| Post-it, badges jaunes, écrans titres traduits | `outils/textes-ecran/` (+ `outils/polices/`) |
| Fiche et photos du produit de l'élève, plans du concurrent remplacés | `outils/photos-produit/` |
| Plans où le personnage montre la boîte du concurrent : même scène refaite par IA avec le flacon de l'élève (Kie GPT Image 2, 10 crédits l'image, accord avant), puis images montées sur le plan (zoom lent, fondus) | `outils/photos-produit/kie_remplacer.py` + `images_ia_sur_plans.py` |
| Flacon concurrent tenu à la main : étiquette de l'élève fondue dans le flacon (forme, lumière, flou, même IA que la vidéo) | `outils/photos-produit/etiquette_en_main.py` |
| Changer un seul plan d'une vidéo finie sans tout recompresser (images clés) | `outils/rendu-1080/remplacer_plan.py` |
| Étiquette nette pour le flacon en main : photo propre du flacon de l'élève (ex. refaite par ChatGPT dans la disposition du concurrent), posée avec `--net` (aucun flou ajouté) | `outils/photos-produit/` (JOURNAL v6) |
| Image plus nette par IA (petites sources) | `outils/ia-nettete/` |
| Effacer les sous-titres SANS flou : vrai décor repris dans les images voisines (LaMa seulement où ça bouge) | `outils/fond-reel/` |
| Pub « mini-film » à plusieurs personnages : une voix par personnage, émotions jouées, calage | `outils/voix-expressives/` |
| Pubs « tableau noir » : mots à la craie et étiquette du flacon refaits | `outils/craie-tableau/` |
| Fond fixe : effacer les sous-titres avec le vrai fond des images voisines ; recaler une sortie Vmake qui a perdu des images | `outils/fond-temporel/` |
| Son au niveau des réseaux (-14 LUFS), sans toucher à l'image ; voix « dans la pièce » (écho du lieu) | `outils/son/` |
| Sous-titres au style de la pub d'origine (blanc, ombre décalée, sans fond) sur une base HD effacée | `outils/sous-titres-original/` |
| Sous-titres karaoké sans bandeau (texte blanc à contour, après l'effaceur) | `outils/sous-titres-karaoke/` |
| Flou qui reste autour des sous-titres d'une vidéo DÉJÀ FINIE (sans dossier de travail) : fond sombre arrondi derrière chaque sous-titre, mêmes mots au même moment (validé par l'élève le 02/12/2026 sur FB1464) | `outils/rendu-1080/fond_sombre_fini.py` (skill `.claude/skills/fond-sombre-sous-titres/`) |
| Rendu en 1080x1920 et vidéo comparative « concurrent / avant / après » | `outils/rendu-1080/` |
| Version 3:4 (1080x1440) ou 4:5 (1080x1350) plein écran, SANS fond flou : cadre choisi plan par plan, sous-titres toujours gardés ; contrôler ce qui est coupé avant le rendu | `outils/rendu-1080/version_3x4.py` + `controle_3x4.py` |
| Produit concurrent tenu en main (pot qui bouge) : étiquette de l'élève collée sur le pot en suivant ses mouvements ; lettres d'un pot qui tourne effacées ; texte d'un bouton changé (« Kup teraz » → « Commander ») | `outils/etiquette/` |
| Décortiquer une vidéo plan par plan (filmé / IA / montage, sous-titres, voix, musique) et sortir les consignes pour la refaire par IA avec le produit de l'élève (gratuit ; génération payante seulement avec accord) | `outils/decortiquer-video/` |
| Musique de fond et bruitages faits maison (aucun droit), sous la voix | `outils/habillage-sonore/` |
| Pub montée à partir de plusieurs vidéos (plans dans l'ordre voulu, textes, voix off ElevenLabs en cache sans repayer, écran de fin avec phrase d'appel dite et écrite, débuts différents « approches », versions 3:4 et 4:5, comparatif « origine, concurrent, approches 1-2-3 » côte à côte) | `outils/montage-plans/` |
| Un mot mal dit (à l'anglaise…) dans une vidéo finie : remplacé sans toucher à la musique ; mot seul lu à l'anglaise par ElevenLabs → l'écrire à la française (« Bètrave ? ») | `outils/son/remplacer_mot.py` |
| Objet à enlever du décor (citrouilles d'Halloween, sac imprimé, filigrane « AI生成 ») : effacé gratuitement par LaMa, recollé sur chaque image si la caméra est fixe | `outils/effacer-objets/` |

## Lien Instagram (Reel) envoyé à la place du fichier
L'élève préfère que je récupère la vidéo moi-même : le lui proposer, et attendre son accord écrit dans la conversation. Alors : `pip install --user yt-dlp`, puis `python3 -m yt_dlp --no-playlist -f "bv*+ba/b" --merge-output-format mp4 -o "<dossier vide>/reel.%(ext)s" "<lien>"` (marché le 27/11/2026 sans connexion Instagram). Si la vérification de sécurité de la session bloque quand même, ne pas contourner : lui expliquer comment télécharger la vidéo et l'envoyer avec le bouton « + ».

## Effacer le texte à l'écran : d'abord l'effaceur gratuit, pas Vmake
Vmake est trop cher pour l'élève (2 crédits par seconde, soit environ 1 000 crédits pour une vidéo de 8 min). Quand la méthode demanderait Vmake (sous-titres incrustés, texte sans fond) :

1. **Effaceur gratuit** (il tourne sur la machine : 0 crédit, 0 €). Il traite les sous-titres blancs à contour sombre.
   - Essai sur 10 s d'abord, puis montrer l'image avant/après à l'élève (SendUserFile) :
     `bash /home/user/mes-videos-amine-ia/outils/effaceur/effacer.sh travail/<REF>/src.mp4 travail/<REF>/essai_effaceur.mp4 --duree 10 --apercu travail/<REF>/essai_effaceur.jpg`
   - Si c'est bon, toute la vidéo, à la place de Vmake :
     `bash /home/user/mes-videos-amine-ia/outils/effaceur/effacer.sh travail/<REF>/src.mp4 travail/<REF>/clean_vmake.mp4 --apercu travail/<REF>/effaceur_avant_apres.jpg`
     puis `python3 amine/scripts/vmake.py travail/<REF> --existant` : il calcule les zones de texte sans appeler Vmake. La suite de la méthode ne change pas.
   - Durée : environ 8 fois la durée de la vidéo (8 min → environ 1 h). L'annoncer à l'élève. Le premier appel de la session installe les outils (quelques minutes).
   - S'il répond « AUCUN sous-titre blanc à contour trouvé », ou si l'aperçu montre des restes : ce style de texte n'est pas encore pris en charge. Passer à l'étape 2 ou 3, et noter le cas dans `outils/effaceur/JOURNAL.md`.
   - Dans le `bilan` de la fiche : `"vmake_s": 0` et `"effaceur": "v<numéro>"`.
2. **Bandeau blanc** (0 crédit) seulement si besoin : quand l'effaceur laisse du flou ou des restes sur un plan, ou si l'élève est pressé. Cacher les sous-titres d'origine sous un bandeau blanc et écrire la traduction en noir dedans. Si l'effaceur passe sans flou, c'est la meilleure solution : la garder.
3. **Vmake** seulement si l'élève le demande, crédits annoncés (2 par seconde de vidéo).

**Règle du 20/12/2026 : l'élève passe lui-même les vidéos sur le SITE de Vmake** (presque gratuit pour lui, bien meilleur que l'effaceur : il a même retrouvé un œil caché par un badge). Moi, je n'appelle jamais Vmake (ni l'API ni le script), sauf cas exceptionnel : alors je lui montre d'abord pourquoi (image avant/après) et j'attends son oui. Quand une pub a du texte incrusté : lui envoyer les vidéos d'origine à passer sur le site (tout le texte effacé, aucune coupe, meilleure qualité), puis reprendre ses sorties. Vmake laisse les logos de marque sur le produit (ex. « NoGlip », patch « M ») : les effacer ensuite (fusion : Vmake là où il a effacé, notre base là où nous avions effacé un logo).

Ne jamais utiliser ProPainter ni MiniMax-Remover, même via Replicate : leurs licences interdisent l'usage commercial, donc les pubs.
Pareil pour rendre les visages plus nets : ni GFPGAN (sa licence inclut le StyleGAN2 de NVIDIA, « recherche seulement », et DFDNet, non commercial), ni CodeFormer (licence S-Lab non commerciale), ni GPEN (non commercial). Vérifié le 28/11/2026 ; l'IA de netteté (`outils/ia-nettete/`, BSD-3) suffit pour les visages.

## Améliorer l'effaceur
Quand l'élève signale un défaut (reste de lettre, tache, scintillement, autre style de texte) : corriger `outils/effaceur/` dans ce dépôt, tester sur la vidéo concernée, noter le changement et le test dans `outils/effaceur/JOURNAL.md`, monter le numéro de `VERSION` dans `effacer.py`, puis l'enregistrer directement sur la branche `main` (sinon les sessions suivantes ne le verront pas).

## Voix gratuite (à la place d'ElevenLabs) et séparation sur la machine (à la place de Replicate)
Mode d'emploi complet : `outils/voix-gratuite/LISEZMOI.md`. Testé sur un Reel de 1 min 40 (dessin animé, 4 personnages, anachid chanté) : la vidéo entière en français, 0 €.
1. **Analyse avec la séparation sur la machine** (pas Replicate) :
   `bash /home/user/mes-videos-amine-ia/outils/voix-gratuite/installer.sh` puis
   `ADCLONER_DEMUCS=local ADCLONER_PYTHON=$HOME/.cache/voix-gratuite/sep/bin/python python3 amine/scripts/analyse.py <vidéo> travail/<REF>`
2. **Paroles isolées du chant** : `bash /home/user/mes-videos-amine-ia/outils/voix-gratuite/voix.sh travail/<REF> separer` (environ 8 fois la durée de la vidéo). Vérifier par une réécoute Groq de `sep/fond.wav` qu'il ne reste aucune parole d'origine.
3. **Qui parle** : repérer les personnages de chaque phrase (images, sens, hauteur de voix), puis écrire `voix/refs.json` (5 à 10 s propres par personnage) et lancer l'étape `refs` : la réécoute doit entendre le texte et rien d'autre.
4. **Script traduit** dans `voix/lignes.json` (`id`, `perso`, `debut`, `fin`, `texte`, `style`), puis l'étape `caler`, pour que la voix tombe sur la bouche (l'élève trouvait la 1re version « décalée ») : couper les répliques aux pauses signalées et corriger les « TROP COURT » et « TROP LONG », puis `caler --ecrire`. Langue cible dans `voix/reglages.json` (`{"langue": "fr"}`) : voix A en 10 langues, voix B en 30. Envoyer le script à l'élève et attendre son « ok », comme avec ElevenLabs (section « Script : l'envoyer à l'élève avant les voix »). Lui signaler les phrases trop fortes (santé, peur, attaques), avec une version plus douce de même longueur. Les mots qui ne sont pas dans la langue d'origine (« Ummi », « Alhamdulillah », « Abu Bhai ») : `"origine": true`, la vraie voix est gardée.
5. **Essai de 30 s avec les deux voix** (`a` et `b` avec `--fin 30`, puis `rendre`), envoyé dans la conversation : l'élève choisit.
6. **Toute la vidéo** avec la voix choisie (environ 3 prises par phrase et 10 s par prise : 15 à 45 min pour 30 phrases), puis `rendre`. Relire `à revoir` dans la sortie : reformuler et regénérer seulement ces phrases.
- Dans le `bilan` de la fiche : `"caracteres_elevenlabs": 0`, `"replicate_appels": 0`, `"voix": "gratuite A v1"` (ou B).
- Écartés : Chatterbox (« nul » pour l'élève) ; XTTS, F5-TTS, Fish Speech, Voxtral (licences non commerciales, interdites pour les pubs).
- ElevenLabs seulement si l'élève le demande (voir « Voix : choisir sur un extrait » plus bas, coût annoncé).

## Qualité : toujours livrer en 1080x1920, la meilleure version dès la 1re livraison
L'élève veut directement la meilleure version, sans allers-retours. Livrer en 1080x1920 (vidéo verticale ; pour un autre ratio, côté court à 1080), même si la source est plus petite.
- Le mieux : rendre directement en 1080. Agrandir la base avant `rendu.py` :
  `ffmpeg -i travail/<REF>/src.mp4 -vf "hqdn3d=1.5:1.5:0:0,scale=1080:1920:flags=lanczos,unsharp=5:5:0.9:3:3:0.0" -c:v libx264 -crf 14 -preset veryfast <dossier 1080>/src.mp4`,
  mettre `largeur`/`hauteur` à 1080/1920 dans l'`analyse.json` du dossier 1080, multiplier par l'échelle (3 pour une source 360x640) les positions et tailles de la section `rendu` (rect, x, y, taille, largeur, rayon), et refaire en 1080 natif les plans faits à partir de photos. Sous-titres, badges et photos sortent nets.
- Si ce n'est pas possible (zones Vmake, blocs automatiques…) : agrandir la vidéo finie avec le même filtre, puis `-c:v libx264 -preset slow -crf 18 -maxrate 3400k -bufsize 6800k -profile:v high -pix_fmt yuv420p -c:a copy -movflags +faststart`.
- **Netteté par IA : TOUJOURS, par défaut, sans le redemander** (choix de l'élève du 28/11/2026, après avoir vu « concurrent / avant / après » sur MYBEET : « c'est parfait »). Dès que la source est plus petite que 1080 de large, agrandir la base avec `outils/ia-nettete/` (Real-ESRGAN, modèle « général ») au lieu du filtre ffmpeg ci-dessus : vrais détails recréés au lieu d'une image molle. 0 €, environ 0,5 s par image (2 h 15 pour 8 min) : annoncer ce temps avec les coûts. Mode d'emploi : `outils/ia-nettete/LISEZMOI.md`.
- **Étapes intermédiaires toujours SANS PERTE** (`-qp 0 -preset ultrafast -pix_fmt yuv444p`), une seule compression à la fin (FB1464, 29/11/2026 : 5 étapes réenregistrées en crf 14 = carrés sur le fond sombre du tableau, la source et l'IA étaient lisses).
- **Sous-titres nets, jamais d'ombre floue** (l'élève, 29/11/2026 : « il reste du flou à côté de chaque sous-titre ») : contour noir franc + petite ombre nette (`finir_karaoke.py`, fiche `"contour": 4, "flou": 0, "espace_mots": 6`). Le halo flou de l'ancien style était pris pour des traces d'effacement.
- **Avec la vidéo finie, envoyer aussi une vidéo comparative** « CONCURRENT | NOTRE VERSION » synchronisée (`outils/rendu-1080/comparer.sh`) : l'élève l'a demandée sur chaque vidéo.
- **Vidéo corrigée : « une vidéo avant et après » = la vidéo comparative entière, côte à côte et synchronisée : concurrent(s) | PREMIÈRE VERSION | DERNIÈRE VERSION** (son de la dernière). Pas de petits extraits du passage changé : l'élève les a refusés le 17/12/2026 (« d'habitude, on faisait le concurrent, la première version et la dernière version »). `comparer.sh` prend autant de colonnes qu'on veut (ex. 3 concurrents + 2 versions). L'image avant | après du changement reste en plus (section « Livraison »).
- **Rendu en 1080 : lancer `outils/rendu-1080/rendu_memoire.py` à la place de `rendu.py`** (même résultat ; `rendu.py` seul peut monter à 13 Go et être coupé sans message dès qu'il y a beaucoup de textes, ex. sous-titres karaoké).
- **Son au niveau des réseaux : toujours, en dernier, avant l'envoi** : `bash outils/son/niveau.sh <finie.mp4> <sortie.mp4>` (-14 LUFS, gain constant + limiteur, image non recompressée). Sur MB1470, la version française sortait 5 dB plus faible que l'originale (-20,7 contre -15,8 LUFS).
- Une seule compression finale (le `crf` de la fiche, 20 conseillé), pas de recompression pour tenir sous 100 Mo : la vidéo est envoyée dans la conversation, environ 300 Mo pour 8 min avec la netteté par IA. Une compression à 98 Mo pour 8 min faisait perdre 15 % de netteté.
- Aucun flou : le nettoyage du texte (effaceur, remplissage, Vmake) ne touche que la zone du texte, jamais les dessins, visages ou produits autour. Si l'effaceur laisse des taches floues sur un plan, utiliser le bandeau blanc sur ce plan.
- **Vérification seconde par seconde avant d'envoyer** (demande de l'élève) : comparer la vidéo d'origine et la version traduite côte à côte, une image par seconde, sur toute la durée, avec des gros plans sur les zones de texte effacées, le produit et les plans remplacés. Corriger tout flou, tache, reste de lettre ou texte mal placé, refaire le rendu, revérifier, et seulement ensuite envoyer la vidéo.

## Script : l'envoyer à l'élève avant les voix
Avant de générer les voix, envoyer dans la conversation le script français complet (moment, personnage, texte d'origine, texte français), plus les textes écrits à l'écran, pour qu'il le lise. Attendre son accord ou ses corrections avant de dépenser des caractères ElevenLabs.

- **Après chaque série de corrections de phrases, relire la liste complète** (numéro, moment, texte) **avant le mixage** : aucune phrase en double, aucune phrase du script validé qui manque. Piège vécu sur MYBEET (28/11/2026) : après une fusion de phrases, les numéros avaient décalé d'un cran ; une correction faite d'après un ancien tableau a remplacé « Les vibrations, le poignet… » par la phrase précédente, dite alors deux fois, et ça n'a été vu qu'après la livraison. Toujours corriger une phrase en vérifiant son ancien texte, jamais seulement son numéro.

## Livraison : la vidéo dans la conversation
**Après chaque changement : une image de ce qui a changé** (l'élève, 03/12/2026 : « je vais pas regarder chaque fois 5 minutes, dis-moi juste ce que tu as changé, avec les images »). Envoyer UNE image avant | après de l'endroit changé (images minutées, partie enlevée ou refaite marquée en rouge) et une ou deux phrases. La vidéo entière en plus, jamais à la place, sans lui demander de la revoir en entier.
Envoyer la vidéo finie directement dans la conversation (outil d'envoi de fichier) : c'est la livraison principale. L'élève ne veut pas passer par le lien GitHub pour la récupérer.
Plusieurs vidéos d'un coup « dans un zip » (04/12/2026) : `zip -0` (sans recompresser), et chaque zip sous 300 Mo, un zip par envoi : la conversation a refusé un zip de 808 Mo (limite 500 Mo) puis un de 443 Mo envoyé avec un autre (limite 400 Mo).
Un seul zip plus gros que ça ne passe par aucun chemin depuis la session (04/12/2026, 808 Mo) : l'envoi vers son Google Drive est refusé pour ce fichier, et une « release » GitHub a été bloquée par la sécurité de la session. Lui envoyer les zips de moins de 300 Mo, et lui dire comment refaire un seul zip sur son ordinateur (tout dézipper dans un même dossier, puis clic droit > Compresser). Ne pas recompresser les vidéos pour faire tenir un seul zip : elles perdent de la netteté.
Et toujours la garder pour de bon (l'élève, 02/12/2026 : « tu étais censé la garder ») : `livrer.sh` avec un .md en premier (il explique comment recoller), la vidéo en parties de moins de 100 Mo (`ffmpeg -i <finie.mp4> -map 0 -c copy -f segment -segment_time 126 -segment_start_number 1 -reset_timestamps 1 <nom>_partie%d.mp4`), `fiche.json` et `controle.txt`. Exemple : `livraisons/2026-12-03/MYBEET_HD_FR_9x16_1080/`.
Les parties vidéo restent sur la branche de la session, pas sur `main` : chaque nouvelle session télécharge tout `main`, et chaque vidéo de 8 min y ajouterait environ 270 Mo. Après une livraison, une amélioration se pousse sur `main` depuis une copie propre (`git fetch origin main && git checkout -b ranger origin/main`, `git cherry-pick <commit>`, `git push origin HEAD:main`), jamais avec `HEAD:main` depuis la branche de la session. Le 03/12/2026, les 4 parties de MYBEET HD sont parties sur `main` par erreur, de cette façon.

## Voix : choisir sur un extrait de la vidéo (« bande-annonce »)
Avec la voix gratuite, l'extrait se fait avec les voix A et B (section « Voix gratuite » plus haut), sans coût. Ce qui suit vaut quand l'élève demande ElevenLabs.
Avant de générer toute la vidéo, l'élève choisit la voix en écoutant un extrait de SA vidéo, pas des phrases sans rapport :
1. D'abord, cloner la voix d'origine pour qu'elle parle français.
2. Si le clone est refusé ou sonne mal : choisir 2 ou 3 voix de la bibliothèque ElevenLabs qui ressemblent le plus à la voix d'origine (genre, âge, timbre, énergie, débit). Si le clone est bloqué, expliquer simplement pourquoi (seule la vraie personne peut valider sa voix).
3. Avec le clone : faire un extrait des 15 à 30 premières secondes de la vidéo, générer les phrases françaises de ce passage avec cette voix, les poser à leur place sur les images (mixage comme pour la version finale, sous-titres pas nécessaires) et l'envoyer dans la conversation, nommé clairement (ex. `extrait_voix_A_clone.mp4`). Ces phrases sont gardées pour la version finale. Pour comparer des voix de bibliothèque (clone bloqué) : 2 voix par personnage, chacune sur UNE réplique courte de la vidéo (environ 30 caractères), avec un fichier audio par voix, nommé clairement (ex. `papi_voix_1_HenryD.mp3`). Seulement la voix française, sans la voix d'origine.
4. L'élève choisit, puis on génère toute la vidéo avec cette voix.
- Coût à annoncer avec le reste : 0 caractère perdu pour le clone (ses phrases sont gardées), environ 30 caractères perdus par voix de bibliothèque non choisie. Le 28/11/2026 (MB1470), les essais sur tout l'extrait avaient fait perdre 313 caractères.
- Pas de reprises automatiques : mettre `"reprises": 0` dans `voix` de la fiche. Après la génération, réécouter soi-même les phrases marquées « à écouter » ou « MAUVAISE » (transcription Groq gratuite, phrase par phrase), et ne régénérer que les vraies erreurs. Les chiffres (« 1100 mg » pour « mille cent milligrammes ») et les homophones (« pâchère » pour « pas chère ») ne sont pas des erreurs. Le 28/11/2026 (MB1470), les reprises avaient coûté 209 caractères, presque toutes pour rien.
- Une voix clonée parle souvent plus vite qu'un narrateur lent : mesurer le débit sur l'extrait et régler la vitesse (0,9 au plus lent) avant de tout générer, sinon il faut refaire des dizaines de phrases.

## Vidéo longue : test gratuit d'abord
Pour une vidéo de plus de 90 s, proposer d'abord un test gratuit : voix d'origine, sous-titres français dans le bandeau, 0 crédit. Il valide la traduction et le rendu avant de dépenser des crédits ElevenLabs.

## Produit de l'élève : sa fiche et ses photos
- Lire sa fiche produit (pour une boutique Shopify, `<lien du produit>.json` donne les textes et les photos) et regarder ses photos.
- Plans qui montrent le produit concurrent : les remplacer par ses photos (recadrage vertical avec zoom lent), en 1080 natif.
- Ne garder que les arguments vrais pour son produit (composition, dosage, procédé, offre, garantie). **Lui demander avant** de changer ou de retirer un argument de la source : lister les écarts trouvés avec sa fiche et attendre sa réponse.

## Fond sonore : demander à chaque vidéo
Après la séparation voix / musique, écouter ce qui reste sous la voix et le décrire à l'élève en une ligne (musique, chants d'oiseaux, voix d'enfants, bruitages…), puis lui demander : garder ou retirer ? Les ambiances comme les chants d'oiseaux ou les voix d'enfants peuvent rester sans problème. Retirer : `"mix": {"fond": "aucun"}` dans la fiche (les bruitages partent avec la musique) ; garder : `"mix": {"fond": "musique"}`.
Musique chantée (anachid, chanson) : la séparation ordinaire range le chant avec les voix, et il disparaît pendant les répliques. Pour la garder, utiliser `sep/fond.wav` de la voix gratuite : il garde le chant et les bruitages, sans les paroles (Reel du 27/11/2026, l'élève a voulu garder l'anachid).

## Séparation voix / musique : toujours, sur la machine d'abord (0 €)
Toujours séparer la voix et la musique, pour toutes les vidéos : il le faut pour cloner les voix et pour le mixage. Par défaut sur la machine (étape 1 de « Voix gratuite » : `ADCLONER_DEMUCS=local`), pas sur Replicate. Replicate seulement si l'élève le demande, ou si la machine n'y arrive pas, coût annoncé. Sur Replicate, pour une vidéo longue (envoi automatique refusé) :
`analyse.py` peut recevoir un refus 403 de Replicate à l'envoi, et une séparation demandée en sortie wav peut rester bloquée (12 min sur un fichier de 88 Mo, annulée). Envoyer `full.wav` avec `curl` sur `https://api.replicate.com/v1/files`, créer la prédiction demucs avec `"format": "mp3", "mp3_bitrate": 320` (environ 25 s pour 8 min), puis convertir les deux pistes en wav dans `dm/htdemucs/full/` (`vocals.wav`, `no_vocals.wav`). Vérifier le statut toutes les 10 s et annuler après 2 min en « processing ».

## Leçons MYBEET (28/11/2026)
- Clonage ElevenLabs bloqué (« detected_captcha_voice ») : ne pas contourner ; chercher la voix d'origine avec `outils/voix-expressives/voix_proches.py` (gratuit) — les pubs IA utilisent souvent des voix de la bibliothèque.
- Valider les voix sur des tests courts AVANT la génération complète : une version refaite = tous les caractères payés deux fois. Les balises d'émotion sont facturées comme du texte.
- Demander d'abord à l'élève s'il peut récupérer la version HD de la pub (bibliothèque Meta, via l'agent branché sur son Chrome) : 720x1280 au lieu de 360x640 donne de vrais détails, mieux que l'IA seule.
- Synchronisation des lèvres (LatentSync payant, MuseTalk gratuit) essayée sur une source 360x640 : gain presque invisible ; ne pas la proposer sur une petite source.
- Lèvres MuseTalk sur toute la vidéo HD (MYBEET v06, 03/12/2026, environ 10 h de calcul) : l'élève trouve la bouche **floue quand le personnage parle** (dents et lèvres plus molles que le reste : netteté mesurée 8 contre 14) et préfère la v05 sans lèvres (« tout ça pour ça »). Ne plus proposer les lèvres, sauf s'il le demande ; et alors, d'abord un essai de 10 s regardé en gros plan 1:1 (dents, coins de la bouche) à côté de l'original, montré à l'élève avant toute vidéo entière.

## Vérifier chaque mot traduit à la craie (29/11/2026)
Avant de livrer, regarder chaque mot traduit à la fin de son plan, à côté de la source (`craie_1080.py --test`). Vérifier qu'il est complet (dernière lettre), sans reste de l'ancien mot, sans tache, chiffres lisibles. Regarder aussi un moment pendant l'écriture (bâton de craie intact dans la main). FB1464 : « NITRATE: », « NITRIQUI » et des restes polonais dans « QUELQUES HEURES » sont passés dans 7 versions sans être vus. Les mots se refont après l'IA de netteté, avec `outils/craie-tableau/craie_1080.py`.
Heures annoncées : toujours les lire avec `date` (+1 h pour Paris), jamais les estimer.
- IA de netteté : lui donner la SOURCE (mots traduits compris) hors bande des sous-titres et la vidéo nettoyée seulement dans la bande, jamais la sortie de l'effaceur entière (carrés de compression sur tout le tableau, FB1464). Comparer une image de la nouvelle version avec l'ancienne (même seconde, zoom 1:1) avant de livrer.

## Toujours demander la vidéo en HD (29/11/2026)
À chaque vidéo à traduire, demander tout de suite à l'élève de l'envoyer dans la meilleure qualité : en HD (1080x1920, ou au moins 720x1280), jamais en SD (360x640). Lui dire la taille reçue, et attendre la version HD avant de lancer quoi que ce soit, sauf s'il confirme qu'il n'y a pas mieux. Une source HD donne de vrais détails : l'IA de netteté ne les invente pas.

## Flou des sous-titres effacés : fond sombre (29/11/2026)
L'élève veut zéro flou là où les anciens sous-titres sont effacés. Par défaut : sous-titres français sur fond sombre arrondi qui couvre aussi la zone effacée (`rendu_karaoke.py --fond-sombre`). Toujours demander d'abord s'il existe une version de la pub sans sous-titres (bibliothèque Meta) : c'est le seul vrai zéro flou sans fond.

## Calculs longs : découper et accélérer (03/12/2026)
L'élève, après des lèvres coupées plusieurs fois dans la nuit (« pourquoi il s'arrête toujours ») : « tu peux découper et accélère ».
- Une tâche de fond est coupée au bout de 2 h, et la machine redémarre parfois seule. Découper chaque gros calcul en étapes de moins de 2 h, qui reprennent où elles se sont arrêtées ; lancer l'étape suivante dès que la précédente finit. **Relancer automatiquement, à chaque arrêt** (coupure des 2 h ou redémarrage de la machine), sans attendre son « relance » (l'élève, 03/12/2026 : « À chaque fois la machine s'arrête, tu la relances automatiquement. On a perdu beaucoup de temps. »), puis le lui dire en une ligne.
- Accélérer : ne refaire que ce qui change (IA de netteté sur la bouche seule après les lèvres : `outils/levres-ia/ia_bouche_seule.py`), 2 compositions de segments en même temps, un seul autre gros calcul à la fois.
- Annoncer l'heure de fin en tenant compte des coupures.

## Visages après Vmake ou l'effaceur : contrôle de près, jamais un visage taché (14/12/2026)
Quand le texte effacé passait sur un visage, Vmake laisse souvent une bouche ou des yeux en bouillie, et parfois un bout d'émoji : invisible sur une planche en petit (4 pubs sur 5 touchées le 14/12, vues seulement de près).
- Avant de livrer : `outils/montage-plans/controle_zones.py` (SOURCE | NETTOYÉE, zone par zone) et `bande_rendu.py` (vidéo finie, en grand, toutes les 0,5 s). Si le défaut est aussi dans la source, ce n'est pas le nôtre.
- Visage taché : couper le plan et recadrer sous le menton à partir du moment abîmé, ou prendre le même geste dans une autre source propre. Émoji sur fond uni : `delogo` limité au moment où il est là. Jamais de `delogo` sur un visage. Détails : `outils/montage-plans/JOURNAL.md` (v12).

## Recherche de concurrents : agent « concurrents-monde » (03/12/2026)
Quand l'élève envoie un produit et demande ses concurrents (Europe, USA, Canada, Australie) : suivre `.claude/skills/concurrents-monde/SKILL.md`. **Boutiques Shopify seulement** (pas d'Amazon ni d'autre site), **avec des pubs actives pour ce produit, dont plus de 3 (au moins 4) qui respectent ses critères** : 400 000 vues ou plus, ou 60-70 €/jour ou plus avec au moins 5 jours de diffusion (sinon : écartée ; les nouveaux, trop récents, vont dans « 🆕 à surveiller »), et toujours chercher celles qui l'ont lancé aujourd'hui ou hier (🆕). Gratuit d'abord (pubs Meta, fiches Shopify), TrendTrack dans le plafond de crédits qu'il donne, plan et coût annoncés avant de lancer. Noter chaque essai (crédits réels, durée) dans son `JOURNAL.md`.

## Pubs du châle chauffant Lovéa : jamais « Noël » (17/12/2026)
L'élève : « Toutes les vidéos que tu as faites et que tu vas faire prochainement, tout ce qui est le mot Noël, on le retire. »
- Jamais le mot « Noël » : ni dans la voix, ni dans les textes à l'écran, ni dans la fin, ni dans le nom des fichiers. À la place : « cet hiver », « le cadeau d'hiver ». Jamais « marché d'hiver » (ça n'existe pas, l'élève le 17/12) : « en balade au marché ».
- Le décor de fêtes (lumières, sapin) peut rester, et le mot « cadeau » aussi, sauf s'il le demande.
- Pour une vidéo déjà faite : changer seulement la phrase, avec `"voix_ctx"` (voir `outils/montage-plans/JOURNAL.md`, v15) : les autres voix ne sont pas repayées.

- Ses derniers choix (17/12/2026 après-midi), après la vidéo des « 5 règles » : « On change juste les noms des concurrents ». On efface les noms et logos des marques concurrentes (outil `outils/etiquette/effacer_marque/`) ; on laisse le décor de fêtes, les colis « prêt à offrir » et les grandes marques sans rapport (sac Louis Vuitton : « on s'en fout »).
- Fin des pubs du châle : « Le cadeau qu'on porte tout l'hiver. Commandez le vôtre dès maintenant. » (voix Claire, texte à l'écran en 4 lignes, « tout l'hiver » en jaune). Choisie le 17/12 parmi 4 phrases tirées des fins de 57 pubs concurrentes ; « …avec ou sans batterie… » refusée (« ça sonne pas très bien »). Générée une seule fois (70 caractères) et recopiée sous la clé de cache de chaque vidéo (même phrase, contexte différent) : aucune autre voix repayée.
- Une pub = la pub concurrente ENTIÈRE, jamais des morceaux (l'élève, 17/12/2026 : « La vidéo fait 49 secondes et toi tu l'as fait que la moitié… Fais exactement la même chose que le concurrent. »). Vidéos 31, 33 et 44 refaites en entier. On ne retire une scène que si elle montre ce que son produit n'a pas (capuche) ou promet ce que sa fiche ne dit pas (machine à laver), et en le lui disant. Phrases déjà payées : reprises du cache par leur texte, seules les nouvelles sont générées.

## Corrections des 23 vidéos du châle (17/12/2026, conversation « CH01 à CH23 ») : règles de l'élève et leçons
Attention : ces consignes ont été données dans cette conversation-là. Une autre conversation du même jour (lignes juste au-dessus) a noté « on change juste les noms des concurrents » et une autre phrase de fin. Si l'élève contredit l'une ou l'autre, c'est sa dernière consigne qui compte : lui demander.
- **100 % OU RIEN (le plus important)** : « Si tu ne sais pas le faire à 100 %, ne le fais pas. Les gens vont croire que c'est des amateurs, une arnaque. » Une correction qui n'est pas parfaite et invisible (image qui se fige, flou, plan refait par l'IA, châle qui change de couleur en cours de vidéo, tache) n'est PAS faite : on garde le plan d'origine animé et on le dit. Jamais d'image fixe à la place d'un plan animé. Sur 23 vidéos, 14 sont restées telles quelles pour cette raison.
- Mot « Noël » retiré partout (voix, texte). « marché d'hiver » n'existe pas (l'élève) : « en balade ». « sur batterie USB » ne veut rien dire : « avec une batterie USB ».
- Décor : sapins et guirlandes de feuillage à retirer, lumières, marché, neige gardés ; boîte et « prêt à offrir » permis ; boîte d'une autre marque à retirer. N'est retiré que si c'est parfait sur le plan animé (presque jamais : caméra à la main, personnage devant le sapin).
- Fin du 17/12 : « avec ou sans batterie » abandonnée. « Si tu connais quelqu'un de frileux, offre-lui ce châle. » choisie (voix Claire, 52 caractères, `cta2/cta_frileux.wav` dans la session). Posée seulement là où l'ancien texte de fin s'efface sans trace : CH05, CH11, CH17. Méthodes qui marchent : plan quasi fixe, LaMa en mode « image » avec un rectangle par boîte de ligne ; boîtes sombres semi-transparentes « dé-assombries » (gain 1/0,56) puis LaMa image par image (CH05). Mode « fixe » sur un grand rectangle : très mauvais.
- Texte de fin : toujours transparent comme l'original (petite boîte ~44-55 % par ligne). Jamais un grand panneau opaque ni un bandeau « Batterie vendue à part » (« on ne voit plus rien, c'est pas sérieux »).
- Netteté : jamais plus flou que l'original (mesurer le Laplacien) ; ne jamais flouter avant de prendre la luminance.
- Envoi : une image avant | après de ce qui change + la vidéo ; à la fin, des comparatifs. Zips de moins de 300 Mo (3 zips pour 470 Mo).
- Agents en parallèle : au plus 4 à la fois (la machine a 4 cœurs, charge 24 à 60 avec 10 agents ; la limite de 5 h de Claude a été atteinte et 3 agents se sont coupés). Quota Groq : 100 transcriptions par jour, ne pas le gaspiller.
- Coût de la journée : environ 78 images Kie (dont presque toutes jamais utilisées à cause de « 100 % ou rien »), ElevenLabs environ 700 caractères.
- Un agent a envoyé par erreur une image dans le compte Higgsfield de l'élève (CH12) : il peut la supprimer.
