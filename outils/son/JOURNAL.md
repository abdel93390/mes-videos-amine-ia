# Journal — son

## 28/11/2026 — MB1470 (Betalia, 4 min 19)
- Constat : la v03 sortait à -20,7 LUFS, 5 dB plus faible que l'originale (-15,8 LUFS). Sur un téléphone, la pub française aurait paru plus faible que les autres.
- Essai 1 : `loudnorm` en deux passes. Il est passé en mode dynamique (crêtes trop fortes pour un simple gain) et a remonté les passages calmes jusqu'à +14 dB (début à l'aéroport, oiseaux de 177 à 208 s, fin), contre +6,7 dB pour les voix. L'équilibre voix / fond était changé : écarté.
- Essai 2 (gardé) : gain constant +6,7 dB + `alimiter` à 192 kHz. Résultat : -14,2 LUFS, crête vraie -1,7 dB, gain 6,5 à 6,7 dB partout, LRA inchangée (10,4), aucun échantillon saturé, son calé sur l'image (décalage 0 ms). Livré en v04.
