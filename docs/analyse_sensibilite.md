# Analyse de sensibilité du portefeuille obligataire

**Projet 2 – Groupe 2 – Contribution d'Ikram – Semaine 6**

## 1. Objectif

Cette analyse complète les indicateurs déjà calculés pour le portefeuille. Elle étudie l'effet d'une variation parallèle des rendements actuariels (YTM) sur la valeur des cinq obligations simulées.

Il s'agit d'une analyse complémentaire réalisée à partir des fonctions déjà présentes dans `src/pricing.py`. Elle ne crée pas une nouvelle fonctionnalité Odoo.

## 2. Portefeuille de référence

| Obligation | Maturité (ans) | Coupon (%) | Nominal | Prix initial |
|---|---:|---:|---:|---:|
| OBL-1A | 1 | 2,0 | 100 | 99,5 |
| OBL-2A | 2 | 2,5 | 100 | 99,0 |
| OBL-3A | 3 | 3,0 | 100 | 98,8 |
| OBL-4A | 4 | 3,3 | 100 | 98,5 |
| OBL-5A | 5 | 3,5 | 100 | 98,0 |
| **Total** | | | | **493,8** |

La valeur initiale du portefeuille est donc de 493,8 unités monétaires. Sa duration modifiée est de 2,7689 ans selon les résultats de référence du projet.

## 3. Méthode

Pour chaque obligation, le YTM initial est retrouvé par la fonction `ytm_bissection`. Un même choc `Δy` est ensuite appliqué au YTM de chacune des cinq obligations.

Trois résultats sont comparés :

1. **Revalorisation exacte** : recalcul du prix de chaque obligation avec le taux `y + Δy`.
2. **Approximation par duration** :
   \[
   \frac{\Delta P}{P}\approx -D_{\mathrm{mod}}\Delta y
   \]
3. **Approximation par duration et convexité** :
   \[
   \frac{\Delta P}{P}\approx
   -D_{\mathrm{mod}}\Delta y+
   \frac{1}{2}C(\Delta y)^2
   \]

Les chocs testés sont de -1, -0,5, +0,5 et +1 point de pourcentage. Par exemple, un choc de +0,5 point signifie ajouter 0,005 au taux exprimé sous forme décimale.

## 4. Résultats

Les résultats ci-dessous sont calculés à partir des cinq obligations simulées du dépôt et des fonctions existantes de `src/pricing.py`.

| Choc parallèle des taux | Valeur exacte | Variation exacte | Variation estimée par duration | Variation estimée par duration + convexité |
|---:|---:|---:|---:|---:|
| -1,00 point | 507,7788 | +2,8309 % | +2,7689 % | +2,8297 % |
| -0,50 point | 500,7122 | +1,3998 % | +1,3845 % | +1,3997 % |
| +0,50 point | 487,0379 | -1,3694 % | -1,3845 % | -1,3693 % |
| +1,00 point | 480,4217 | -2,7092 % | -2,7689 % | -2,7081 % |

Les valeurs du tableau sont arrondies à quatre décimales. Le script `scripts/analyse_sensibilite.py` permet de reproduire les calculs et d'exporter les résultats dans `docs/analyse_sensibilite_resultats.csv`.

## 5. Interprétation

Les résultats illustrent la relation inverse entre le rendement actuariel et le prix d'une obligation : lorsque les taux augmentent, la valeur du portefeuille diminue ; lorsque les taux diminuent, sa valeur augmente.

L'approximation par duration seule donne une estimation linéaire. Elle est utile pour mesurer rapidement la sensibilité, mais elle ne représente pas la courbure de la relation prix-taux.

L'ajout de la convexité améliore ici la précision : pour les quatre scénarios étudiés, l'estimation duration-convexité est plus proche de la revalorisation exacte que l'estimation par duration seule.

Cette conclusion concerne uniquement le portefeuille simulé et les chocs parallèles testés. Elle ne constitue pas une garantie pour des obligations réelles ni pour des déplacements non parallèles de la courbe des taux.

## 6. Reproductibilité

Depuis la racine du dépôt :

```bash
python scripts/analyse_sensibilite.py
```

Le script utilise les fonctions `prix`, `ytm_bissection` et `variation_prix_approx` du module `src/pricing.py`. Il écrit le fichier `docs/analyse_sensibilite_resultats.csv`.

## 7. Limites

- L'analyse repose sur cinq obligations simulées et des coupons annuels.
- Le choc est supposé parallèle et identique sur les YTM des cinq obligations.
- Les variations de spread de crédit, de liquidité et de fiscalité ne sont pas modélisées.
- La duration et la convexité sont des approximations locales ; la revalorisation exacte reste la référence pour les scénarios considérés.
