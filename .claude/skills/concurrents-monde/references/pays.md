# Pays et langues

Chercher **par langue** : une recherche Meta avec les mots d'une langue, sur tous les pays de cette langue.
Ordre conseillé (les plus gros marchés d'abord) : US, DE, GB, FR, IT, ES, CA, AU, NL, PL, SE, BE, AT, CH, puis les autres.
Les noms anglais se cherchent en plus sur tous les pays européens : beaucoup de boutiques font leurs pubs en anglais partout.
Seulement des boutiques Shopify : pas d'Amazon, pas de marketplace.

| Langue (code) | Pays (codes ISO pour `countries`) | Devise |
|---|---|---|
| Anglais (en) | US, GB, IE, CA, AU, MT | USD, GBP, EUR, CAD, AUD |
| Allemand (de) | DE, AT, CH, LU | EUR, CHF |
| Français (fr) | FR, BE, CH, LU, CA (Québec) | EUR, CHF, CAD |
| Espagnol (es) | ES | EUR |
| Italien (it) | IT, CH | EUR, CHF |
| Néerlandais (nl) | NL, BE | EUR |
| Polonais (pl) | PL | PLN |
| Portugais (pt) | PT | EUR |
| Suédois (sv) | SE (et une partie de FI) | SEK |
| Danois (da) | DK | DKK |
| Norvégien (no) | NO | NOK |
| Finnois (fi) | FI | EUR |
| Tchèque (cs) | CZ | CZK |
| Slovaque (sk) | SK | EUR |
| Hongrois (hu) | HU | HUF |
| Roumain (ro) | RO | RON |
| Bulgare (bg) | BG | EUR |
| Grec (el) | GR, CY | EUR |
| Croate (hr) | HR | EUR |
| Slovène (sl) | SI | EUR |
| Lituanien (lt) | LT | EUR |
| Letton (lv) | LV | EUR |
| Estonien (et) | EE | EUR |

## Ce que chaque source montre selon la zone
- **UE** : la bibliothèque Meta publie les pubs actives et, par la loi, leur portée. TrendTrack en tire des estimations de dépense.
- **Royaume-Uni, Suisse, Norvège** : pubs visibles ; portée et dépense moins complètes. Le dire.
- **USA, Canada, Australie** : pubs actives et dates visibles (vérifier dans Chrome si l'outil ne renvoie rien), mais **pas de portée ni de dépense publiées**. Seules les estimations TrendTrack (ventes, trafic) donnent une idée de la taille.

## Taux de change
Convertir les prix en € au taux du jour, en notant la source et la date (BCE ou recherche web « 1 USD en EUR »). Ne jamais deviner un taux.
Taux BCE gratuit : `curl -sL "https://api.frankfurter.app/latest?from=USD&to=EUR"` (changer USD par la devise).
