# Journal — son

## 28/11/2026 — MB1470 (Betalia, 4 min 19)
- Constat : la v03 sortait à -20,7 LUFS, 5 dB plus faible que l'originale (-15,8 LUFS). Sur un téléphone, la pub française aurait paru plus faible que les autres.
- Essai 1 : `loudnorm` en deux passes. Il est passé en mode dynamique (crêtes trop fortes pour un simple gain) et a remonté les passages calmes jusqu'à +14 dB (début à l'aéroport, oiseaux de 177 à 208 s, fin), contre +6,7 dB pour les voix. L'équilibre voix / fond était changé : écarté.
- Essai 2 (gardé) : gain constant +6,7 dB + `alimiter` à 192 kHz. Résultat : -14,2 LUFS, crête vraie -1,7 dB, gain 6,5 à 6,7 dB partout, LRA inchangée (10,4), aucun échantillon saturé, son calé sur l'image (décalage 0 ms). Livré en v04.

## 28/11/2026 — MB1470 : voix « dans la pièce » (`piece.py`)
- Lieux : dehors 0-34 s (aéroport, extérieur de la maison), grande pièce 34-180 s (séjour, cuisine), pièce 205-260 s (salon, témoignage face caméra).
- Essai d'égaliser le timbre des voix françaises sur celui des voix d'origine (spectre moyen par scène) : écarts incohérents d'une scène à l'autre (la voix de la personne compte plus que la pièce). Abandonné.
- Essai de mesurer l'écho des voix d'origine (pente de décroissance après chaque phrase) : 1,2 à 1,9 s, même dehors, donc on mesure la fin des mots, pas la pièce. Abandonné : réglages fixes par type de lieu.
- Essai envoyé à l'élève sur 51,5-66,5 s (cuisine) : actuel / léger (force 1) / marqué (force 1,8), mis au même volume.

## 29/11/2026 — MB1470 : calage sur la bouche
- L'élève voyait un décalage bouche / voix. Débuts : écart médian 0,03 s (bons). Durées : 30 phrases sur 56 hors de ±15 %.
- 19 phrases réécrites (671 caractères ElevenLabs ; clones maman et garçon recréés depuis les extraits gardés puis supprimés), 9 ralenties de 10-12 % (atempo).
- Résultat sur les 25 phrases retouchées : 1 → 18 dans la bonne durée. Restent longues : mots très courts (« Pas chère ? », « Le lien est en dessous. » chez Patrick, voix posée).
