# Gestion de portefeuille obligataire — Groupe 2

## Présentation

Ce projet académique vise à développer une solution de suivi et d'analyse financière d'un portefeuille d'obligations via la plateforme Odoo 17.

## Équipe

| Compte GitHub   | Prénom | Rôle S1 → S4             | Rôle S5 → S7 (après rotation) |
|-----------------|--------|--------------------------|-------------------------------|
| Eya200004       | Aya    | Quant / Data             | Développeuse Odoo             |
| imane-el-arrach | Imane  | Développeuse Odoo        | Ingénieure IA / Testeuse      |
| ikraammel       | Ikram  | Ingénieure IA / Testeuse | Cheffe de projet              |
| zineb1237       | Zineb  | Cheffe de projet         | Quant / Data                  |

La rotation des rôles a lieu à la fin de la semaine 4. Les deux vues du planning sur sept semaines sont disponibles ici :

- [Planning prévu et réalisé](docs/gantt.png)
- [Planning prévisionnel](docs/gantt_previsionnel.png)
- [Source Excel éditable et historique](docs/gantt_source.xlsx)
- [Script de régénération](docs/gantt_s5.py)

Les semaines réellement réalisées ne sont indiquées que lorsqu'elles sont établies par les preuves disponibles; sinon, elles restent « À confirmer ».

## Objectifs

- Concevoir des modèles de données adaptés aux titres obligataires.
- Calculer l'ensemble des indicateurs et ratios financiers clés.
- Implémenter et intégrer ces modules métiers au sein d'Odoo.
- Analyser et valoriser le portefeuille grâce à l'exploitation des données.

## Environnement technique

- Odoo 17 (Community Edition)
- Python
- PostgreSQL 15
- Docker & Docker Compose
- Git & GitHub

## Structure du projet

- `addons/cours_derives/` : module Odoo (modèles, vues, données de démo).
- `src/` : code source Python (par exemple `src/pricing.py`).
- `tests/` : suites de tests unitaires et d'intégration.
- `notebooks/` : notebooks d'analyse et de traitement de données.
- `data/` : fichiers et jeux de données de référence.
- `docs/` : documentation, Gantt (`gantt.png`) et notes de passation.

## Lancement

1. Exécuter la commande suivante à la racine du dépôt :

```bash
docker compose up -d --build
```

2. Ouvrir <http://localhost:8069> dans le navigateur.
3. Créer la base de données : choisir un nom, définir le mot de passe maître et cocher « Données de démo ».
4. Activer le mode développeur, aller dans Applications, puis installer le module `cours_derives`.

## Mise à jour du module après modification

```bash
docker compose exec odoo odoo -d NOM_BASE -u cours_derives --stop-after-init
```

Remplacer `NOM_BASE` par le nom de la base créée à l'étape 3.

## Tests

```bash
pytest tests/
```

## Arrêt du projet

```bash
docker compose down
```