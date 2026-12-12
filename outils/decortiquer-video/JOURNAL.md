# Journal — décortiquer-video (rea-video)

## 12/12/2026 — 1er essai
- Installé dans un venv (Python 3.13 de la session), version testée : voir `VERSION` dans installer.sh. 3 min, 0 €.
- Vidéo : source américaine de la pub 5 Lovéa qui vend (SnowPal, « I have finally found the perfect gift for Mom », 31 s, 720x1280).
- `decompose` : 172 s (dont téléchargement des modèles). 18 plans repérés, voix IA (TTS) + musique ~132 BPM, 16 lignes de sous-titres.
- Sans relecture : « IA ou filmé : à confirmer » partout (vidéo recompressée). Relecture faite par Claude sur la planche :
  tout est IA (preuve : texte illisible sur les cartons « Bshchlemr Steclal Sahl »), sauf le plan 11 (photo animée).
- Après `apply-review` : plan de refabrication en 5 générations (≈ 27 s de vidéo IA) + 1 photo animée, consignes anglaises
  par plan prêtes dans `video/remake.md`.
- Utile pour : refaire une pub IA concurrente avec le produit de l'élève (consignes + images de départ des plans).
