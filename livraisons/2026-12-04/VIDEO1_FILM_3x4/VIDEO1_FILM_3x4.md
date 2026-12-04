# VIDEO1_FILM_3x4

Vidéo 1 (film, père et fils, Betalia, 5 min 30) recadrée en 3:4 (1080x1440) le 04/12/2026, à partir de « video 1 faite.mp4 » (Drive, dossier « nouveau ads »). Mention « Généré par IA » (0-1,6 s) remise en bas du cadre.

Vidéo en 4 parties de moins de 100 Mo (limite de GitHub). Pour la recoller :

```bash
for i in $(seq 1 4); do echo "file 'VIDEO1_FILM_3x4_partie$i.mp4'"; done > liste.txt
ffmpeg -f concat -safe 0 -i liste.txt -c copy VIDEO1_FILM_3x4.mp4
```

Le fichier *_plans.json donne le cadre gardé (haut du cadre en pixels de la vidéo 9:16) pour chaque plan.
