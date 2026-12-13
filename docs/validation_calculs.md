# Validation des calculs financiers : semaine 5



## 1. Ce qui a été vérifié

- Les fonctions d'entrée de `src/pricing.py` : `analyser_obligation`, `analyser_portefeuille` et `courbe_zero_coupon`.
- Les données du projet : 5 obligations (OBL-1A à OBL-5A), nominal 100, maturités 1 à 5 ans.
- Unités : taux en %, maturités en années, montants en monnaie.
- Méthode : script `scripts/verif_s5.py` et suite de tests `pytest`.

| Nom | Maturité | Coupon (%) | Nominal | Prix de marché |
|---|---|---|---|---|
| OBL-1A | 1 | 2,0 | 100 | 99,5 |
| OBL-2A | 2 | 2,5 | 100 | 99,0 |
| OBL-3A | 3 | 3,0 | 100 | 98,8 |
| OBL-4A | 4 | 3,3 | 100 | 98,5 |
| OBL-5A | 5 | 3,5 | 100 | 98,0 |

## 2. Résultats Python

### Par obligation (`analyser_obligation`)

| Obligation | YTM (%) | Macaulay (ans) | Modifiée | Convexité |
|---|---|---|---|---|
| OBL-1A | 2,5126 | 1,0000 | 0,9755 | 1,9032 |
| OBL-2A | 3,0228 | 1,9755 | 1,9175 | 5,5607 |
| OBL-3A | 3,4277 | 2,9129 | 2,8164 | 10,7841 |
| OBL-4A | 3,7104 | 3,8108 | 3,6744 | 17,4251 |
| OBL-5A | 3,9486 | 4,6692 | 4,4919 | 25,3269 |

### Portefeuille (`analyser_portefeuille`)

| Indicateur | Résultat | Référence rapport S2 |
|---|---|---|
| Valeur totale | 493,8 | 493,8 |
| Duration de Macaulay | 2,8672 | 2,8672 |
| Duration modifiée | 2,7689 | 2,7689 |

### Courbe zéro-coupon (`courbe_zero_coupon`)

| Maturité | Taux zéro (%) | Facteur d'actualisation | Taux forward (%) |
|---|---|---|---|
| 1 | 2,5126 | 0,9755 | 2,5126 |
| 2 | 3,0292 | 0,9421 | 3,5485 |
| 3 | 3,4454 | 0,9034 | 4,2827 |
| 4 | 3,7397 | 0,8634 | 4,6276 |
| 5 | 3,9914 | 0,8223 | 5,0042 |

## 3. Contrôles de cohérence

- La duration de Macaulay est inférieure ou égale à la maturité pour chaque obligation.
- Duration modifiée = Macaulay / (1 + YTM) pour chaque obligation.
- Les facteurs d'actualisation sont compris entre 0 et 1 et décroissent avec la maturité.
- Le taux forward de 0 à 1 an est égal au taux zéro à 1 an.
- Contrôle du bootstrap : en réévaluant chaque obligation avec la courbe zéro-coupon, on retrouve son prix de marché (99,5 ; 99,0 ; 98,8 ; 98,5 ; 98,0).

Résultat : `python scripts/verif_s5.py` affiche « TOUS LES CONTRÔLES PASSENT ».

## 4. Tests Python (`pytest`)

`pytest -v` : **70 tests passent, 0 échec**.

| Fichier | Tests | Contenu |
|---|---|---|
| `tests/test_pricing.py` | 51 | prix, YTM, durations, convexité, bootstrap, portefeuille, courbe zéro-coupon |
| `tests/test_courbe.py` | 8 | module IA `src/courbe.py` |
| `tests/test_modele_courbe.py` | 11 | modèle IA sauvegardé et garde-fou sur les maturités |

Tests Odoo (`addons/cours_derives/tests/`) : **à compléter** (résultat et commande utilisée).

## 5. Comparaison Python / Odoo

À remplir avec Aya après avoir cliqué sur les boutons de calcul dans Odoo (même jeu de 5 obligations).

| Indicateur | Python | Odoo | Écart |
|---|---|---|---|
| Valeur totale | 493,8 | | |
| Duration de Macaulay | 2,8672 | | |
| Duration modifiée | 2,7689 | | |
| Taux zéro 1 an (%) | 2,5126 | | |
| Taux zéro 2 ans (%) | 3,0292 | | |
| Taux zéro 3 ans (%) | 3,4454 | | |
| Taux zéro 4 ans (%) | 3,7397 | | |
| Taux zéro 5 ans (%) | 3,9914 | | |

Conclusion : à compléter (les valeurs Odoo et Python sont-elles identiques à 10⁻⁴ près ?).

## 6. Corrections et limites

**Corrections** : aucune correction nécessaire dans `src/pricing.py`. Les résultats correspondent aux valeurs du rapport S2. *(À modifier si une correction est faite pendant l'intégration.)*

**Limites** :
- Seulement 5 obligations, donc 5 points pour la courbe.
- Coupons annuels uniquement.
- Le bootstrap exige une obligation par maturité consécutive et le même nominal pour toutes.
- Le YTM est cherché par bissection entre 0 % et 100 %.