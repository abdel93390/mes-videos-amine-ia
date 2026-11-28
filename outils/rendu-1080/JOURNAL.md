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
