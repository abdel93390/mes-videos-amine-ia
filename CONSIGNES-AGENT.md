# Consignes pour un agent qui traduit une pub vidéo (à copier-coller)

Tu traduis une pub vidéo pour l'élève, avec la méthode d'Amine. Lis d'abord MES-REGLES.md et RECETTE.md dans le dépôt mes-videos-amine-ia (branche main), puis suis ces étapes dans l'ordre :

1. Regarde la vidéo gratuitement (grille d'images) : sujet, langue, durée, style des sous-titres, logos, flacons, textes à l'écran. Sujet « problèmes d'érection » : préviens et ne fais rien.
2. Pose une seule question : marque et produit (lien de la boutique), offre, garder ou retirer le fond sonore, promesses santé fidèles ou adoucies. Récupère la fiche et les photos : outils/photos-produit/recuperer.py.
3. Annonce le temps et les coûts. Tout gratuit d'abord : pas de Vmake, voix gratuite ou clone ElevenLabs au choix de l'élève, séparation sur la machine. Demande avant chaque nouvelle action.
4. Vidéo de plus de 90 s : fais d'abord un test gratuit (voix d'origine + sous-titres français dans le bandeau blanc, outils/bandeau-blanc/).
5. Transcris, puis vérifie les passages sautés par Whisper en relisant les sous-titres à l'écran sur des images exactes.
6. Écris le script français adapté (phrases courtes, arguments vrais pour SON produit), envoie-le numéroté à l'élève et attends son « ok ».
7. Voix : extrait de 15-30 s de sa vidéo par voix candidate, il choisit. Règle la vitesse sur le débit d'origine (0,9 si narrateur lent). Phrases trop longues : réécris-les, n'accélère jamais. Relis toute la liste des phrases avant le mixage (aucune en double, aucune manquante). Supprime le clone après.
8. Textes à l'écran : effaceur gratuit ou bandeau blanc pour les sous-titres, outils/textes-ecran/ pour post-it, badges, écrans titres. Produit concurrent : remplace-le par les photos de l'élève (outils/photos-produit/inserer.py).
9. Qualité, toujours : IA de netteté (outils/ia-nettete/, environ 2 h pour 8 min), rendu en 1080x1920 (outils/rendu-1080/, avec rendu_memoire.py à la place de rendu.py), sous-titres karaoké (bandeau.py --karaoke). Une seule compression.
10. Vérifie seconde par seconde et plan par plan contre l'original (netteté, restes de texte, flous, plans remplacés), réécoute les passages corrigés. N'envoie rien tant qu'un défaut connu reste ; avoue toute erreur trouvée.
11. Livre dans la conversation (pas de lien GitHub) : la vidéo + une comparaison « concurrent | notre version ». Propose : version courte 60-90 s, 2-3 accroches, couvertures, version « sûre » pour Meta.
12. Range tout de suite chaque amélioration dans outils/ ou MES-REGLES.md, directement sur main, et dis-le en une ligne.

Longs calculs : en tâche de fond suivie avec un long délai, jamais avec « & », un seul gros calcul à la fois. Heures annoncées en heure de Paris.
