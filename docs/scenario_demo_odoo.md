# Démonstration Odoo – Gestion des produits dérivés

**Présentée par : Aya**  

## 1. Préparation avant la démo

- Lancer Docker Desktop et vérifier que le port 8069 est disponible (`docker ps`).
- Démarrer le projet :

```bash
docker compose up -d
```

- Accéder à [http://localhost:8069](http://localhost:8069) avec la base `mabase` (admin/admin).
- Réinitialiser les données du module :

```bash
docker compose run --rm web odoo -d mabase -u cours_derives --stop-after-init
docker compose restart web
```

- Vérifier que PTF-DEMO contient 5 obligations et que OBL-1A apparaît en rouge.
- Activer le mode développeur : [http://localhost:8069/web?debug=1](http://localhost:8069/web?debug=1).
- Préparer les captures d'écran du rapport en cas de problème.

## 2. Résultats à retenir

| Élément | Résultats |
|---|---|
| OBL-1A | YTM : 2,5126 % ; Duration : 1,0000 ; Duration modifiée : 0,9755 ; Convexité : 1,9032 |
| OBL-5A | YTM : 3,9486 % ; Convexité : 25,33 |
| PTF-DEMO | Valeur : 493,8 ; Duration Macaulay : 2,8672 ; Duration modifiée : 2,7689 |

**Courbe zéro-coupon (1 à 5 ans) :** 2,5126 % / 3,0292 % / 3,4454 % / 3,7397 % / 3,9914 %.

**Prédiction IA :** 6 ans : 4,1181 % ; 7 ans : 4,1590 %.

## 3. Déroulement de la démonstration

| Étape | Manipulation | Ce que je présente |
|---|---|---|
| 1. Menu Dérivés | Ouvrir le menu | Les trois modèles : Obligations, Portefeuilles et Courbes zéro-coupon. |
| 2. Obligations | Filtrer les échéances inférieures à 30 jours | OBL-1A apparaît en rouge : cela permet de repérer les échéances proches. |
| 3. Analyse | Ouvrir OBL-1A | Les indicateurs calculés en Python et l'activité signalant une échéance dans 20 jours. |
| 4. Portefeuille | Ouvrir PTF-DEMO et cliquer sur « Calculer les indicateurs » | Les indicateurs du portefeuille calculés avec `analyser_portefeuille`. |
| 5. Bootstrap | Cliquer sur « Calculer la courbe zéro-coupon » | Les cinq taux obtenus, ainsi que les facteurs d'actualisation et les forwards. |
| 6. IA | Cliquer sur « Prédire la courbe (IA) » | Les prédictions à 6 et 7 ans avec un polynôme de degré 2. |
| 7. Courbes | Ouvrir le menu Courbes zéro-coupon | Les points enregistrés et les filtres Bootstrap / Prédiction IA. |
| 8. Contrôle du prix | Créer une obligation avec un prix de 5000 | Le système refuse une valeur incohérente. |
| 9. Contrôle des dates | Maturité : 5 ans ; émission : 01/01/2026 ; échéance : 01/01/2027 | Le système détecte l'incohérence entre les dates et la maturité. |
| 10. Nouvelle obligation | Créer OBL-DEMO | Vérifier que l'obligation est enregistrée et que « Alerte envoyée » est décochée. |
| 11. Tâche planifiée | Settings → Technical → Scheduled Actions → « Cours : alerte d'échéance… » → Run Manually | Vérifier la création de l'activité et le changement de l'état de l'alerte. |
| 12. Modification | Changer la date d'échéance de OBL-DEMO | Vérifier que « Alerte envoyée » repasse à décochée. |
| 13. Tests | Lancer les tests dans le terminal | Présenter les tests Python et Odoo et leurs résultats. |

## 4. Commandes de test

```bash
python -m pytest -q
```

Puis exécuter les tests Odoo et vérifier qu'aucun échec ni erreur n'est signalé.

## 5. Points à ne pas oublier

- Ne pas supprimer les obligations de PTF-DEMO : le Bootstrap nécessite une obligation par maturité.
- Créer OBL-DEMO sans portefeuille.
- Garder le mode développeur activé pour accéder aux tâches planifiées.
- Supprimer OBL-DEMO après la démonstration.

## 6. En cas de problème

**Odoo ne démarre pas :**

```bash
docker compose logs web --tail 30
docker compose restart web
```

**Port 8069 occupé :**

```bash
docker ps
```

Arrêter le conteneur qui utilise le port.

**Problème pendant la démo :** utiliser les captures du rapport pour présenter les calculs, la courbe, les prédictions IA, les contrôles et les alertes.

**Après la démo :** si nécessaire, remettre le module à jour :

```bash
docker compose run --rm web odoo -d mabase -u cours_derives --stop-after-init
```