# Habillage sonore : musique de fond et bruitages, faits maison (0 €, aucun droit)

À quoi ça sert : donner du rythme à une pub qui n'a que la voix. Tout est **synthétisé sur la machine** (accords, arpège, battement doux, whoosh, pop, ding) : pas de banque de sons, donc aucune licence à vérifier et aucun risque de réclamation sur les pubs.

## Utilisation (après mix.py : `mix.wav` = voix finale)
`~/.cache/voix-gratuite/sep/bin/python /home/user/mes-videos-amine-ia/outils/habillage-sonore/habillage_sonore.py travail/<REF> --niveau -26 --pop 58.33,62.97,85.4 --ding 67.56,72.72 --fin-musique 85.4`
- Garde la voix seule dans `mix_voix.wav` (une fois) et réécrit `mix.wav` = voix + musique + bruitages. Relancer la commande repart de `mix_voix.wav`.
- `--niveau` : musique en dB sous la voix (crête). -26 conseillé : discret. La musique baisse encore quand la voix parle.
- `--whoosh auto` : un whoosh aux changements de plan, au moins 6 s d'écart (ou une liste de secondes).
- `--pop` : quand le produit apparaît ; `--ding` : sur les mots de l'offre (temps lus dans `tts/<id>.json`, mot par mot) ; `--fin-musique` : la musique remonte un peu sur la carte de fin.

## Vérifier
- Whisper (Groq) n'entend plus la voix dès qu'il y a de la musique, même très bas (essai MYB3 : texte « ... » à -33 dB). Réécouter la voix sur `mix_voix.wav`, pas sur le mix final.
- Proposer à l'élève de la garder ou de la retirer (`cp mix_voix.wav mix.wav`).
