# Tableau Google Sheet

Un onglet par produit : « Concurrents – <produit> ». Lire l'en-tête existant avant d'écrire ; ne jamais écraser une ligne ; pas de doublon (même domaine = même ligne).
Seulement des boutiques Shopify (test Shopify passé) avec au moins une pub active pour ce produit le jour du relevé.

## Bloc 1 : une ligne par boutique concurrente
| Colonne | Contenu |
|---|---|
| Nouveau | 🆕 si produit mis en ligne ou 1re pub aujourd'hui ou hier (par rapport à la date du relevé) |
| Concurrent | nom de la boutique ou de la marque |
| Boutique | lien de la page du produit |
| Type | marque / revendeur |
| Même produit ? | oui / proche |
| Lancé le | date de mise en ligne du produit (`published_at` de `/products.json`) ou de la 1re pub vue, avec la source |
| Pays de la boutique | code ISO |
| Pays de vente ou de pub | codes ISO, séparés par des virgules |
| Prix (devise) | ex. 39,90 USD |
| Prix (€) | au taux du jour |
| Offre | lots, promo, cadeau, livraison, garantie |
| Pubs actives | nombre (au moins 1) + source (Meta / TrendTrack) |
| Plus ancienne pub active | date (JJ/MM/AAAA) |
| Nouvelles pubs 14 j | oui / non |
| Meilleure pub | lien |
| Accroche | promesse + format, une ligne |
| Ventes 30 j (estimation) | en $, source TrendTrack |
| Trafic mensuel (estimation) | visites, source TrendTrack |
| Avis | note / nombre (boutique, Trustpilot) |
| Trouvé par | photo / Meta / TrendTrack / nouveaux / similaires |
| Date du relevé | JJ/MM/AAAA |
| Remarques | risques, doutes, ce qui n'a pas pu être vérifié |

Une case sans donnée : « pas trouvé » ou « non vérifié », jamais 0.

## Bloc 2 : une ligne par pays (sous le bloc 1, ou onglet « Pays – <produit> »)
| Pays | Statut (🟢 libre / 🟠 possible / 🔴 saturé / ⚪ non vérifié) | Boutiques avec pubs actives | Dont 🆕 | La plus grosse | Prix médian (€) | Remarque |
