# Journal — sous-titres karaoké sans bandeau

## 28/11/2026 — MB1470 (Betalia, 4 min 19, effaceur + sous-titres blancs à contour)
- 135 sous-titres, 994 morceaux de texte ; texte de chaque sous-titre identique aux mots de la voix (0 écart).
- Aperçu sur 5 images : espacement naturel ; mais sur les photos Betalia (fond rose), le mot en rose se lisait mal (« offerte. ») : ajout de `--plans_autre` (mot dit en jaune 255,212,0 sur ces plans).
- Rendu v06 avec `rendu_memoire.py`.

## 02/12/2026 — MYBEET en HD : karaoké sur la vidéo finie (`karaoke_fini.py`)
- L'élève : sous-titres « multicolores, comme le rouge, comme sur un autre » = karaoké rose Betalia de MB1470.
- 1er essai : 109 sous-titres sur 238 avec un nombre de mots différent entre l'image et la voix : cartes Google, écran du téléphone, carte de fin et fondus des titres pris pour des sous-titres ; « « » de Whisper comptés comme des mots ; espaces de 10 px pris pour des lettres (« dit que » collés). Corrigé : zone des sous-titres seulement, mots sans lettre écartés, coupure à 8 px.
- Résultat : 174 sous-titres, 582 mots, 6 écarts restants (horloge par lettres). Les 17 trous sans karaoké vérifiés en image : aucun sous-titre oublié.

## 02/12/2026 — FB1464 (tableau noir) : karaoké posé sur la v17 à fond sombre (`mots_dans_fond.py`)
- But : la v17 (sous-titres sur grand fond sombre) avec fond serré autour des mots et mot dit en rose. Le karaoké « voix seule » (mots repérés image par image) colorait toute la ligne quand le flacon ou la craie touchait les lettres : remplacé par un plan fixe par phrase.
- `mots_dans_fond.py <v17> <v08 sans fond> <transcription> <plan.json>` : lettres = blanc dans le fond sombre (v17 plus sombre que v08), **et bordées de noir dans la v08** (les lettres de l'étiquette du flacon, blanches sur rose sans contour, ne sont plus des mots : « par jour, » coupé en 4 mots, 2:48).
- Mot coupé à l'image (« tra|îne » : trait de craie qui le traverse, 3:07) : 1 boîte de trop → recollage de la paire qui fait le mieux coller largeurs et nombres de lettres (écart < 0,06), sinon rien (« froid, » dit plus tard). L'écart entre mots (14-20 px) ne permet pas de les distinguer.
- Phrase coupée en deux morceaux (main qui passe) : les mots dits dans le morceau d'avant / d'après comptent (« froid, » seul face à 5 mots ; « c'est | c'est Betalia. »).
- Extrait 2:40-3:10 : 25 sous-titres, 97 mots, 5 écarts image/voix (« 1100 mg » écrit en 3 mots, « par jour, » collés à l'image : horloge par lettres). Vérifié une image par seconde + image par image autour des débuts de phrase. Envoyé à l'élève.

## 03/12/2026 — FB1464 entier : `mots_par_police.py` remplace `mots_dans_fond.py`
- 1re vidéo entière (v18, plan de `mots_dans_fond.py`) vérifiée 1 image/s : beaucoup de mots colorés à moitié (« lo|urdes », « c|irculation », « re|met », « p|lus ») : boîte du mot prise sur une image où la main en cachait un bout, morceaux de main ou de craie comptés comme des mots (8 boîtes pour 6 mots), et 49 phrases sur 171 où l'image et la voix n'avaient pas le même nombre de mots.
- Nouvelle idée : les sous-titres de la v08 viennent du rendu de la méthode (Liberation Sans Bold 45, y 1358, interligne 1,28, 26 lettres par ligne, fiche `v08_dazz.json`). On réécrit chaque morceau possible du texte de la fiche avec cette police et on garde le meilleur (F1 entre lettres écrites et lettres vues, ±2 px). Vérifié : la boîte de chaque mot écrite ainsi tombe au pixel près sur l'image (« la sonnette d'alarme. » : 320-759 des deux côtés).
- Extrait 2:40-3:10 : 27 phrases sur 28 lues mot pour mot (la 28e, « là, » cachée par la main : sans karaoké). Phrase à moitié cachée : reprend le texte de sa voisine si tout ce qu'on voit en fait partie.
- Défaut de la v08 (déjà dans la v17) : « confiance, » et « c'est Betalia. » se chevauchent 6 images à 2:43.
- Vidéo entière (v19) : 181 phrases à l'image, 180 lues mot pour mot (« là, » cachée par la main : sans karaoké). Vérifiée 1 image/s : mots colorés en entier, plus de fond vide entre les phrases. Défaut trouvé : « : » de « semaines : » compté comme un mot (clignotait en rose) → un signe seul est collé au mot d'avant (v20).
- Fin de la pub (« AJOUTE AU PANIER » à la craie, 3:08-3:28) : fonds plus grands que le texte et craie visible à travers, comme dans la v17 (la craie blanche est prise dans le cadre du texte) : pas changé.
