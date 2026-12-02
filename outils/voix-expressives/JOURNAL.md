# Journal des voix expressives

## v1 — 28/11/2026 (MYBEET → Betalia, 6 personnages, 5 min 37)
- 1re version avec des voix « narrateur » de la bibliothèque (eleven_multilingual_v2) : l'élève a trouvé les voix plates. 5 900 caractères perdus quand on a tout refait : valider la voix AVANT la génération complète.
- Clonage des 4 voix principales bloqué deux fois (detected_captcha_voice), même après passage à un abonnement supérieur : ce sont sans doute des voix de la bibliothèque. `/v1/similar-voices` a retrouvé des voix polonaises très proches (Adam, Magdalena, Luke, Rafał, Ian), qui parlent français avec eleven_v4 (réécoute Whisper : français).
- eleven_v4 + balises d'émotion : répliques plus longues (souffles, pauses). Correctifs : couper le souffle d'avant au-delà de 0,35 s, accélération ≤ 1,12, raccourcir ~8 répliques ; retard max 0,61 s.
- Mots courts seuls mal prononcés (« Je lis » entendu « Alice ») : reformuler (« Je cherche »).
- Coût de la vidéo : environ 5 100 caractères (dont ~1 800 de balises) pour 129 répliques.

## 29/11/2026 — « à un moment, tu parles anglais » (MYBEET 1435027404874910, v03)
- Réécoute de chaque réplique sans imposer la langue (`ecoute_langue.py`) : 8 répliques courtes eleven_v4 avec accent étranger
  (« Non. » → « No. », « Des semaines. » → « This man. », « Et aucun effet. » → « He ook chan die fey », « Betterave » → « BetRave »,
  « Lien en dessous. » → « L'île-dessus ! »). controle.py ne les voyait pas (il impose le français).
- Corrigé sans payer : les prises de la v01 (eleven_multilingual_v2, mêmes voix, dossier tts_v2) étaient toutes bien en français ;
  posées au même moment de parole, puis réécoutées dans le mixage final. 0 caractère.

## 29/11/2026 — bouche qui continue de parler après la voix (MYBEET 1435027404874910)
- `levres.py` : 12 répliques où les lèvres bougeaient encore plus de 0,5 s après la voix française.
- 3 réécrites plus longues et régénérées (Michel : « …moi aussi, je suis passé exactement par là ? », « …quand la betterave est travaillée
  à basse température. », « Les vaisseaux s'ouvrent à nouveau, et ils se détendent. ») ; 6 ralenties de 11 % (atempo 0,89, même début de parole).
- Erreur : la femme (« Ton fils a un petit garçon… ») rallongée pour rien, Whisper avait « étiré » le mot suivant « Musisz » sur 3 s ;
  la voix dépassait alors les lèvres de 0,9 s : ancienne prise remise (85 caractères perdus). levres.py ignore maintenant ces mots.
- Après : 3 alertes restantes, dont 2 fausses (mots de la réplique suivante).

## 02/12/2026 — mot seul lu à l'anglaise (MYBEET, eleven_v4)
- « Betterave ? » et « Betterave. » seuls : lus « Better of? » / « Betrave? » en anglais, même avec `language_code: fr` dans text-to-dialogue.
- Remède : écrire le mot à la française, « Bètrave ? » : prononciation française du premier coup (Groq, langue non imposée : French). Vérifier chaque réplique d'un ou deux mots avec `ecoute_langue.py`.
