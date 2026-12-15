# Montage de pubs à partir de plans (outil commun)

Monte une pub verticale 1080x1920 (ou 4:5 1080x1350) à partir d'un fichier « plan » JSON :
les morceaux de vidéos sources dans l'ordre voulu, les textes à l'écran, la voix off française (ElevenLabs, mise en cache),
la musique et l'écran de fin (marque, offre, bouton, site). Créé le 09/12/2026 pour les 8 pubs du châle chauffant Lovéa™.

## Mise en place pour une nouvelle pub
1. Copier l'outil dans le dossier de travail :
   `mkdir -p travail/<REF>/kit && cp outils/montage-plans/monter.py travail/<REF>/kit/ && cp -r outils/montage-plans/musique travail/<REF>/kit/`
2. Dans `monter.py`, remplir `BASES` : un nom court par vidéo source (déjà nettoyée de ses textes, en 1080x1920 si possible),
   avec son fichier, un recadrage éventuel et un filtre en plus (ex. `delogo` d'un logo resté).
3. Écrire un plan JSON (exemples dans `exemples/`), puis :
   `cd travail/<REF> && python3 kit/monter.py plans/<nom>.json` → `rendu/<nom>.mp4` + `rendu/<nom>_planche.jpg`.

## Ce qu'on peut régler (détail en tête de `monter.py`)
- Plan : `src`, `debut`, `fin` (secondes dans la source), `texte` (`**mot**` en jaune, `\n` pour passer à la ligne), `pos` ou `y`, `zoom`, `vitesse`, `voix`, `voix_plans`.
- Fin : `lignes`, `bouton`, `site`, `offre` (badge rouge, ex. `"**-50 %** en ce moment"`), `y_lignes`, `vitesse`.
- `musique` : `noel`, `douce` ou `aucune` (musiques ElevenLabs Music du compte de l'élève, dans `musique/`).

## Payer le moins possible la voix (ElevenLabs)
- Chaque phrase est gardée dans `kit/voix_cache/` : on peut refaire le montage 100 fois sans repayer.
- La clé du cache contient aussi les phrases d'avant et d'après. Pour changer UNE phrase sans repayer les autres :
  ajouter `"voix_ctx": "<ancien texte>"` sur la phrase changée ; pour une phrase AJOUTÉE : `"voix_ctx": ""`.
- `CACHE_SEUL=1 python3 kit/monter.py …` : s'arrête au lieu de payer si une phrase manque (vérifier qu'un nouveau montage ne coûte rien).

## Début différent (accroche) pour tester plusieurs ouvertures
Copier le plan, mettre devant 1 ou 2 plans avec une phrase nouvelle (`"voix_ctx": ""`) : seule cette phrase est payée (environ 40 caractères).
Vérifier que les images de l'accroche ne reviennent pas plus loin dans la pub (sinon couper ce passage plus loin).

## Version 3:4 (choix de l'élève pour le fil d'actualité) ou 4:5
`FORMAT=34 CACHE_SEUL=1 python3 kit/monter.py plans/<nom>.json` → `rendu/<nom>_3x4.mp4` (1080x1440). Même réglage `y45` que pour la 4:5.
`FORMAT=45 CACHE_SEUL=1 python3 kit/monter.py plans/<nom>.json` → `rendu/<nom>_4x5.mp4` (textes et écran de fin replacés, voix en cache).
Regarder une image par seconde : si un visage est coupé en haut, ajouter `"y45": 0` sur ce plan (0 = garder le haut, 0.5 = milieu, 1 = bas).
`y45` ne change rien à la version 9:16.

## Comparaison à 3 (demandée par l'élève sur chaque pub)
`comparer3.sh` : AMÉRICAINE | CONCURRENT FR | NOTRE VERSION, côte à côte avec les durées et un compteur de secondes, son de notre version.

`comparer_approches.sh <sortie> <origine> <concurrent> <approche1> [approche2] [approche3]` : jusqu'à 5 vidéos côte à côte (480 px chacune), son de l'approche 1. Étiquettes : `ETIQ1="AMÉRICAINE"`.

Écran de fin sans promo (v10) : `"fin": {"lignes": [], "appel": "Commandez dès maintenant\nsi vous voulez éviter\nd'avoir **froid**\npendant l'hiver", "appel_taille": 66, "bouton": "Je commande", "site": "velyzio.com", "y_lignes": 1450, "voix": "…", "voix_ctx": ""}`.
Les correspondances source américaine / concurrent sont écrites dans le script pour le châle : les adapter à chaque produit.
(Outil général pour 2 ou 3 vidéos : `outils/rendu-1080/comparer.sh`.)

## Contrôle de près avant de livrer (v12, 14/12/2026)
Vmake (comme l'effaceur) tache les visages quand le texte passait dessus et laisse parfois un bout d'émoji.
Sur une planche de l'image entière en petit, ça ne se voit pas. Pour chaque pub :
1. `python3 outils/montage-plans/controle_zones.py travail/<REF>/vm/<n>` → `zones_<n>_*.jpg` (SOURCE | NETTOYÉE).
2. `python3 outils/montage-plans/bande_rendu.py rendu/<nom>.mp4 150 900 0.5 <sortie.jpg> 0 12` (puis 12-24, 24-36).
3. Visage taché → plan coupé + `cadre` sous le menton, ou même geste pris dans une autre source propre ; émoji sur
   fond uni → `delogo` avec `enable='between(t,a,b)'`. Détails et exemples : JOURNAL v12.
4. `python3 outils/montage-plans/caler_vitesses.py travail/<REF>/plans/<nom>.json` après chaque changement de plans.
5. `python3 outils/montage-plans/flash_fin_plan.py rendu/<nom>*.mp4 --images <dossier>` (v13) : trouve les 1 à 3 images
   d'une autre scène collées entre deux plans ou à la fin (boîte d'une autre marque, bouton allumé). Une planche ne
   les montre pas. Réparer en finissant le plan 0,04 s avant la coupure de la source, puis relancer le contrôle.

## Licence
Code écrit pour l'élève (libre d'usage). Musiques : ElevenLabs Music générées sur son compte. Police : Poppins (OFL).
