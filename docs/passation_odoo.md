# Passation Odoo (S4) : Imane vers Aya

Ce document permet de reprendre la partie Odoo du projet sans avoir suivi son développement.

## Lancer le projet
1. `docker compose up -d --build` (la première fois seulement `--build` est long : il installe numpy et scipy).
2. Mettre à jour le module après toute modification de XML ou de modèle :
   `docker compose run --rm web odoo -d mabase -u cours_derives --stop-after-init`
3. Après toute modification de code Python : `docker compose restart web`, puis Ctrl+F5 dans le navigateur.
4. Tests Odoo :
   `docker compose run --rm web odoo -d mabase -u cours_derives --test-tags /cours_derives --stop-after-init`
5. Tests Python : `python -m pytest -q` (limité au dossier `tests/` par `pytest.ini`).

Si le port 8069 est déjà pris, un autre conteneur Odoo tourne : `docker ps`, puis `docker stop <nom>`.

## Où est quoi
| Fichier | Rôle |
|---|---|
| `src/pricing.py` | Tout le calcul financier. Odoo l'appelle, il n'est jamais recopié. |
| `addons/cours_derives/models/obligation.py` | `cours.obligation` : champs saisis et indicateurs calculés via `analyser_obligation`. |
| `addons/cours_derives/models/portefeuille.py` | `cours.portefeuille` : valeur et durations pondérées, bouton « Calculer la courbe zéro-coupon ». |
| `addons/cours_derives/models/taux_zero.py` | `cours.taux_zero` : un point de la courbe (maturité, taux, facteur, forward). |
| `addons/cours_derives/views/` | Vues liste, formulaire, recherche (filtre d'échéance), menus. |
| `addons/cours_derives/data/obligation_demo.xml` | Portefeuille et 5 obligations de démonstration. |
| `addons/cours_derives/tests/` | Tests `TransactionCase`. |

## Règles à connaître
- **Unités.** `src/` renvoie le YTM en pourcentage ; Odoo stocke les taux en décimal (0,025126) et les affiche en pourcentage avec `widget="percentage"`. La conversion est faite dans le modèle (`/ 100`).
- **`jours_avant_echeance` n'est pas stocké** (il dépend de la date du jour). Pour filtrer, on utilise `date_echeance`.
- Dans une vue liste, un champ utilisé dans `decoration-*` doit être présent dans la vue.
- OBL-1A a une échéance toujours à 20 jours de la date de mise à jour du module : c'est voulu, pour démontrer la coloration et le filtre.
- Le bootstrap exige une obligation par maturité (1, 2, 3, ...), un seul nominal, et pas de doublon.

## Ce qui reste (plan S5)
- Appeler le modèle d'IA d'Ikram (`src/courbe.py`) depuis un bouton du portefeuille (lissage et extrapolation de la courbe).
- Tâche planifiée (cron) qui signale les obligations dont l'échéance est à moins de 30 jours.
- Tests Odoo pour ces deux fonctions.
