# VIDEO2_DESSIN_ANIME_3x4

Vidéo 2 (dessin animé, extrait de betterave Betalia) recadrée en 3:4 (1080x1440) plein écran, sans fond flou, le 04/12/2026. Chaque plan cadré pour garder visages et sous-titres ; sous-titres de la vidéo d'origine gardés. Son inchangé (-14 LUFS).

Vidéo en 6 parties de moins de 100 Mo (limite de GitHub). Pour la recoller :

```bash
for i in $(seq 1 6); do echo "file 'VIDEO2_DESSIN_ANIME_3x4_partie$i.mp4'"; done > liste.txt
ffmpeg -f concat -safe 0 -i liste.txt -c copy VIDEO2_DESSIN_ANIME_3x4.mp4
```

Le fichier *_plans.json donne le cadre gardé (haut du cadre en pixels de la vidéo 9:16) pour chaque plan.
