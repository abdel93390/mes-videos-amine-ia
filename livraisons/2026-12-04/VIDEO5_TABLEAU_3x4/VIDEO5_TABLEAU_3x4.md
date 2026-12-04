# VIDEO5_TABLEAU_3x4

Vidéo 5 (tableau noir à la craie, Betalia, 3 min 28) recadrée en 3:4 (1080x1440) le 04/12/2026, à partir de « video 5 faite.mp4 » (Drive, dossier « nouveau ads »).

Vidéo en 2 parties de moins de 100 Mo (limite de GitHub). Pour la recoller :

```bash
for i in $(seq 1 2); do echo "file 'VIDEO5_TABLEAU_3x4_partie$i.mp4'"; done > liste.txt
ffmpeg -f concat -safe 0 -i liste.txt -c copy VIDEO5_TABLEAU_3x4.mp4
```

Le fichier *_plans.json donne le cadre gardé (haut du cadre en pixels de la vidéo 9:16) pour chaque plan.
