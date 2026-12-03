# Données obligataires

## ⚠️ Données simulées
Ces 5 obligations sont **simulées**, ce ne sont pas des titres cotés réels.
Elles ne servent qu'à l'exercice et ne doivent pas être utilisées pour une décision financière.

## D'où viennent les chiffres
Elles viennent de l'exemple du guide du Projet 2 (rapport S2), repris dans
`notebooks/01_donnees.ipynb`.
Elles ne sont pas calées sur les taux publiés par Bank Al-Maghrib ou la BCE.

## Comment elles ont été construites
- Nominal de 100 pour toutes, coupons annuels, maturités de 1 à 5 ans (consécutives, nécessaire au bootstrap).
- Les prix sont inférieurs à 100 (décote), de façon cohérente avec une courbe de taux croissante de 2,5 % à 4 %.
- `load_bonds()` (`src/data.py`) valide les colonnes, ajoute le montant du coupon
  (`taux_coupon_pct / 100 × nominal`) et trie par maturité.

## Colonnes de `bonds.csv`
| Colonne | Signification |
|---|---|
| nom | identifiant de l'obligation |
| maturite | durée en années (entier) |
| taux_coupon_pct | coupon annuel en % du nominal |
| nominal | valeur faciale |
| prix_marche | prix de marché simulé |

## Valeurs de référence (S2)
OBL-1A : YTM = 2,5126 %. OBL-5A : YTM = 3,9486 %, convexité = 25,33.