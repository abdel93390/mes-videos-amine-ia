---
name: concurrents-monde
description: "Analyser en profondeur UN produit et trouver tous les concurrents qui le vendent ou en font la pub en Europe (UE, Royaume-Uni, Suisse, Norvège), aux USA, au Canada et en Australie : boutiques, marques, marketplaces, prix, offres, pubs actives, ventes estimées, accroches, puis carte des pays saturés / libres et tableau Google Sheet. Utiliser quand l'utilisateur dit « trouve les concurrents », « qui vend ce produit », « concurrence en Europe / aux USA / dans le monde », « analyse le marché de ce produit », « fais la liste des concurrents », même sans le mot concurrent. Pour un simple verdict « je lance ou pas en France », le skill analyse-produit suffit."
---

# Concurrents d'un produit : Europe, USA, Canada, Australie

L'utilisateur vend des produits avec des pubs Meta. Il t'envoie **un** produit. Ton travail : comprendre le produit à fond, trouver toutes les boutiques et marques qui vendent **le même produit** dans les pays visés, puis lui dire où c'est saturé, où c'est libre, à quel prix ça se vend et avec quelles accroches.

## Règles de base
- Français, tutoiement, simple et court. Liens en clair, jamais entre backticks.
- **Ne jamais inventer un chiffre** : chaque nombre a sa source (Meta, page du site, Amazon, TrendTrack « estimation »). Pas trouvé = « pas trouvé », jamais « 0 ».
- **Gratuit d'abord** : bibliothèque de pubs Meta, recherche web, fiches Shopify `.json`, Chrome. TrendTrack (crédits) ensuite, sans dépasser le plafond.
- **Demander avant d'agir** : avant de lancer, annoncer le plan, les pays, le plafond de crédits et le temps, puis attendre son « ok ». Toute action en plus (suivi de marques, tâche automatique, nouveau tableau) : demander d'abord.
- **Même produit seulement** : un produit qui ressemble n'est pas un concurrent direct. Le classer « proche » (autre forme, autre fonction), à part.
- Un produit à la fois. Plusieurs produits envoyés : les faire un par un.

## 0. Départ : une seule question, seulement pour ce qui manque
- **Le produit** : lien de fiche (Shopify, Amazon, AliExpress…), lien de pub, lien d'une photo, ou nom. Une photo collée dans le chat ne passe pas dans la recherche par image : prendre la photo sur la fiche, ou demander un lien.
- **Pays** : par défaut toute l'Europe (UE + Royaume-Uni + Suisse + Norvège), USA, Canada, Australie (`references/pays.md`).
- **Plafond de crédits TrendTrack** pour ce produit (proposer 100).
- **Où ranger le tableau** : nouvel onglet du « Tableau de Recherche Produit », ou nouveau Google Sheet.

Puis `check_credits` (TrendTrack) et annoncer en 3 lignes : plan, crédits prévus (au plus le plafond), temps (voir `JOURNAL.md` pour les durées réelles). Attendre « ok ».
Pas de crédits TrendTrack, ou connecteur absent : tout faire avec Meta, le web et Chrome, et dire ce qui n'a pas pu être mesuré.

## 1. Fiche d'identité du produit (gratuit)
- Fiche Shopify : ajouter `.json` au lien du produit (`…/products/<nom>.json`) : titre, description, prix, variantes (lots), photos. Autre site : lire la page (web-fetch, sinon Chrome).
- Noter : ce que c'est, à quoi ça sert, pour qui, la promesse principale, matière / taille / contenance, prix constaté.
- **Signature du produit** : 3 ou 4 traits qui permettent de dire « c'est le même » (forme, couleur, fonction, accessoire). Elle sert au tri (étape 3).
- **Noms de recherche** : le nom générique et 3 à 5 synonymes en anglais (ce que les gens tapent, ce que disent les pubs), puis leur traduction dans chaque langue des pays visés (`references/pays.md`). Ajouter les noms de marque déjà connus.
- 1 à 3 liens publics de photos (la principale, sur fond neutre si possible).

## 2. Chercher : 5 filets
Tenir une liste de travail : une ligne par boutique ou marque (nom, site, pays, où elle a été trouvée).
**Compter les crédits** : `check_credits` avant et après chaque étape TrendTrack ; s'arrêter au plafond et le dire. Coûts connus :

| Outil TrendTrack | Coût |
|---|---|
| `search_products` | 4 par produit renvoyé |
| `search_shops` | 4 par boutique renvoyée (5 avec `include`) |
| `analyze_product` | 4 + 1,5 par pub |
| `get_landing_page` | 2 (+1 avec l'historique) |
| `search_tiktok_library`, `search_google_ads_library` | 1 par vidéo ou pub renvoyée |
| `search_shops_by_image`, `search_ads`, `find_similar_shops`, `brief_competitor` | à mesurer, noter dans `JOURNAL.md` |

**A. Par la photo (TrendTrack, le filet le plus efficace)**
- `search_shops_by_image` (image_url, limit 20) : les boutiques qui vendent un produit qui ressemble, plus gros annonceurs d'abord, une ligne par marque (ses autres sites dans `otherStorefronts`).
- Page suivante (`search_id` + `offset`) seulement si les derniers résultats sont encore le même produit, et dans le plafond.
- Peu de résultats : refaire avec une 2e photo (autre angle).

**B. Pubs Meta, langue par langue (gratuit)**
- `ads_library_search` : `ad_active_status` ACTIVE, `search_terms` = un nom de recherche dans la langue, `countries` = tous les pays de cette langue (`references/pays.md`), limit 50. 2 ou 3 noms par langue. Puis les noms anglais sur tous les pays européens : beaucoup de boutiques font leurs pubs en anglais partout.
- Noter pour chaque annonceur : page, lien de la pub, date de début (→ jours actifs), pays.
- **Hors UE (USA, Canada, Australie)** : la bibliothèque y montre moins de choses. Si un pays hors UE ne renvoie rien, vérifier dans Chrome (facebook.com/ads/library, pays + mot-clé) ; sinon écrire « non vérifié ». Jamais « 0 concurrent » sur la seule bibliothèque Meta.
- L'outil répond qu'il faut un compte pub actif : passer par Chrome, ou le dire.

**C. Pubs et produits TrendTrack, pays par pays**
- `search_ads` : query = nom de recherche, `ad_languages` = langue, `country` = pays (US, CA, AU marchent : ça filtre les pays ciblés), status active, limit 20, `max_ads_per_brand` 2 (pour voir plus de marques).
- `search_products` : query = « nom1 / nom2 / nom3 » (au moins un des termes), `selling_countries` = pays visés, limit 10 à 20 : ventes estimées sur 30 jours, pubs actives, prix.

**D. Les concurrents des concurrents**
- `find_similar_shops` sur les 3 à 5 plus gros concurrents trouvés (limit 10, `sort_by` relevance). Ne garder que ceux qui vendent le même produit (vérifier sur leur site).

**E. Marketplaces et web (gratuit)**
- Recherche web avec les noms de chaque langue : l'Amazon de chaque pays et les grandes places de marché locales (`references/pays.md`), Google Shopping, sites de marque, TikTok Shop. Exemple : `"<nom>" site:amazon.de`.
- Amazon bloque souvent les robots : Chrome si disponible, sinon donner les liens de recherche à l'utilisateur.
- En option, dans le plafond : `search_tiktok_library` (limit 10) et `search_google_ads_library` (limit 10).

## 3. Trier
- Garder une boutique seulement si sa page montre le même produit (signature de l'étape 1). Sinon : « proche », ou retirer.
- Fusionner les doublons : une marque avec plusieurs sites ou pays = une seule ligne, avec la liste des pays.
- Type : **marque** (fabrique le produit, son logo dessus), **revendeur / dropshipper**, **marketplace** (vendeur Amazon, eBay…).

## 4. Fiche de chaque concurrent
Pour tous : nom, site (lien), pays de la boutique, pays où il vend ou fait de la pub, type, même produit ou proche.
Pour les 15 à 20 plus gros (pubs actives, trafic, ventes), en plus :
- **Prix et offre** : prix dans sa devise et en € (taux du jour, source notée), lots, promo, cadeau, livraison, garantie. Boutique Shopify : `<site>/products/<nom>.json` (gratuit).
- **Pubs** : nombre de pubs actives (Meta), plus ancienne pub active depuis (jours), nouvelles pubs ces 14 derniers jours (oui / non), lien de la meilleure pub.
- **Accroche** : la promesse et le format de sa meilleure pub (face caméra, avant/après, démonstration…), en une ligne.
- **Taille** : ventes estimées sur 30 jours et trafic mensuel (TrendTrack, « estimation », en $). Portée et dépense UE : `get_landing_page` sur sa page produit, seulement pour les 3 à 5 plus gros.
- **Avis** : note et nombre d'avis (Trustpilot, Amazon).
- `brief_competitor` (résumé complet d'une boutique) : seulement sur les 2 ou 3 plus gros, si le plafond le permet.

## 5. Lecture pays par pays
Pour chaque pays (ou groupe de pays de même langue) :
- nombre de concurrents actifs (pubs actives ou ventes visibles), le plus gros, depuis quand ;
- statut : 🟢 **libre** (aucun concurrent actif trouvé), 🟠 **possible** (1 à 3), 🔴 **saturé** (plus de 3 qui font de la pub depuis des semaines), ⚪ **non vérifié**. Hors UE, la dépense n'est pas publiée : statut jugé sur le nombre d'annonceurs et leur ancienneté, et le dire ;
- prix du marché : le plus bas, le médian, le plus haut (en €).

Puis : les 3 à 5 accroches qui reviennent chez les plus gros (à adapter, jamais à copier mot pour mot, et pas de reprise de leurs vidéos telles quelles), et les risques vus (marque déposée, seul vendeur = la marque elle-même, promesse santé refusée par Meta, produit saisonnier…).
Le statut se fonde sur des signaux, pas sur une garantie de ventes : le dire ainsi.

## 6. Tableau Google Sheet
- Lire d'abord le tableau et son en-tête ; ne jamais écraser une ligne ; pas de doublon.
- Un onglet par produit, « Concurrents – <produit> », plus un bloc « Pays ». Colonnes : `references/tableau.md`.
- Sans connecteur Google Sheets : fichier .xlsx envoyé dans la conversation.

## 7. Rendu dans la conversation (court)
```
**[Produit]** : N concurrents trouvés (X même produit, Y proches) dans Z pays

**Le produit** : ce que c'est, promesse, prix constaté

**Carte des pays**
🔴 saturé : …
🟠 possible : …
🟢 libre : …
⚪ non vérifié : …

**Les 5 plus gros**
1. Nom (lien) : pays, prix X €, N pubs actives depuis le JJ/MM, ventes ≈ X $/mois (estimation TrendTrack), accroche « … »
…

**Prix du marché** : de X € à Y € (médian Z €)
**Accroches qui reviennent** : …
**Risques** : …
**Pas vérifié** : …
**Tableau** : lien
**Crédits TrendTrack utilisés** : N (plafond P)
```

## 8. Après
- Proposer, sans le faire : suivre les 5 plus gros dans TrendTrack (brandtracker) ou une vérification automatique chaque semaine (nouveaux concurrents, nouvelles pubs) ; récupérer leurs meilleures vidéos pour les traduire.
- Si le dépôt `mes-videos-amine-ia` est ouvert : ajouter une entrée dans `.claude/skills/concurrents-monde/JOURNAL.md` (date, produit, pays, crédits réels par étape, durée, ce qui a marché ou bloqué). Si une étape a mal marché, améliorer ce skill. Enregistrer directement sur `main`, puis le dire en une ligne.
