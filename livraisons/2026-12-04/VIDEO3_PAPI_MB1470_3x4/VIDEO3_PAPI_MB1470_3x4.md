# VIDEO3_PAPI_MB1470_3x4

Vidéo 3 (MB1470 « papi et la betterave », 4 min 19) recadrée en 3:4 (1080x1440) le 04/12/2026. « video 3.mp4 » du Drive étant la comparaison côte à côte, la vraie version finie a été prise : MB1470_FR_9x16_v16 (branche claude/loving-allen-o0a3pi). Badge « Généré par IA » (0-5 s) remis en bas du cadre (pixels d'origine).

Vidéo en 3 parties de moins de 100 Mo (limite de GitHub). Pour la recoller :

```bash
for i in $(seq 1 3); do echo "file 'VIDEO3_PAPI_MB1470_3x4_partie$i.mp4'"; done > liste.txt
ffmpeg -f concat -safe 0 -i liste.txt -c copy VIDEO3_PAPI_MB1470_3x4.mp4
```

Le fichier *_plans.json donne le cadre gardé (haut du cadre en pixels de la vidéo 9:16) pour chaque plan.
