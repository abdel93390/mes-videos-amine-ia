# Son : niveau des réseaux sociaux

`niveau.sh` met le son d'une vidéo finie à **-14 LUFS** (le niveau qu'Instagram, Facebook et TikTok visent), sans toucher à l'image (`-c:v copy`, aucune recompression).

```bash
bash /home/user/mes-videos-amine-ia/outils/son/niveau.sh travail/<REF>/<video>.mp4 travail/<REF>/<video>_son.mp4
```

- Gain **constant** + limiteur de crêtes : l'équilibre voix / fond du montage ne bouge pas.
- Le script affiche le niveau avant / après, la crête vraie et un contrôle : le gain doit rester presque le même partout (écart 5 %-95 % de 1 dB environ). Un écart plus grand veut dire que le limiteur travaille trop : baisser un peu la voix forte au mixage plutôt que de forcer.
- À lancer en dernier, sur la vidéo finie, avant l'envoi. Durée : environ 1 min pour 4 min de vidéo.
- 0 €, tourne sur la machine.
