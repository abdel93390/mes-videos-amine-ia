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
