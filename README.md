# Gestion de portefeuille obligataire — Groupe 2

## Présentation

Ce projet académique vise à développer une solution de suivi et d'analyse financière d'un portefeuille d'obligations via la plateforme Odoo 17.
## Équipe

| Compte GitHub   | Prénom | Rôle actuel            |
|-----------------|--------|------------------------|
| Eya200004       | Aya    | Quant / Data           |
| imane-el-arrach | Imane  | Développeuse Odoo      |
| ikraammel       | Ikram  | Ingénieure IA /Testeuse|
| zineb1237       | Zineb  | Cheffe de projet       |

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

- `addons/cours_derives/` : module Odoo initial (issu du TP 0).
- `src/` : code source principal de l'application.
- `tests/` : suites de tests unitaires et d'intégration.
- `notebooks/` : notebooks d'analyse et de traitement de données.
- `data/` : fichiers et jeux de données de référence.

## Lancement

Exécuter la commande suivante à la racine du dépôt :

```bash
docker compose up -d


