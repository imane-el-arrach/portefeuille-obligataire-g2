from odoo import Command
from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase

# Les 5 obligations simulées du projet : (nom, maturité, coupon %, prix de marché)
OBLIGATIONS = [
    ("OBL-1A", 1, 2.0, 99.5),
    ("OBL-2A", 2, 2.5, 99.0),
    ("OBL-3A", 3, 3.0, 98.8),
    ("OBL-4A", 4, 3.3, 98.5),
    ("OBL-5A", 5, 3.5, 98.0),
]


class TestIntegrationS5(TransactionCase):
    """Boutons du portefeuille : indicateurs, courbe zéro-coupon, prédiction IA."""

    def _creer_portefeuille(self, obligations=OBLIGATIONS):
        return self.env["cours.portefeuille"].create({
            "name": "PTF-S5",
            "obligation_ids": [
                Command.create({
                    "name": nom, "nominal": 100.0, "taux_coupon": coupon,
                    "maturite": maturite, "prix_marche": prix,
                })
                for nom, maturite, coupon, prix in obligations
            ],
        })

    def test_bouton_indicateurs(self):
        ptf = self._creer_portefeuille()
        action = ptf.action_calculer_indicateurs()
        self.assertEqual(action["tag"], "display_notification")
        self.assertAlmostEqual(ptf.valeur_totale, 493.8, places=4)
        self.assertAlmostEqual(ptf.duration, 2.8672, delta=0.0001)
        self.assertAlmostEqual(ptf.duration_modifiee, 2.7689, delta=0.0001)

    def test_indicateurs_suivent_une_modification(self):
        ptf = self._creer_portefeuille()
        ptf.obligation_ids[0].prix_marche = 100.0
        self.assertAlmostEqual(ptf.valeur_totale, 494.3, places=4)

    def test_courbe_marque_les_points_bootstrap(self):
        ptf = self._creer_portefeuille()
        ptf.action_calculer_courbe()
        self.assertEqual(set(ptf.taux_zero_ids.mapped("origine")), {"bootstrap"})
        point_5 = ptf.taux_zero_ids.filtered(lambda t: t.maturite == 5)
        self.assertAlmostEqual(point_5.taux * 100, 3.9914, delta=0.0001)
        self.assertAlmostEqual(point_5.taux_forward * 100, 5.0042, delta=0.0001)
        self.assertAlmostEqual(point_5.facteur_actualisation, 0.82227, delta=0.00001)

    def test_prediction_ia(self):
        ptf = self._creer_portefeuille()
        ptf.action_predire_courbe()
        observes = ptf.taux_zero_ids.filtered(lambda t: t.origine == "bootstrap")
        predits = ptf.taux_zero_ids.filtered(lambda t: t.origine == "ia").sorted("maturite")
        self.assertEqual(len(observes), 5)
        self.assertEqual(predits.mapped("maturite"), [6, 7])
        # Valeurs du polynôme de degré 2 sur la courbe du bootstrap (en décimal)
        attendus = [4.1181, 4.1590]
        for point, attendu in zip(predits, attendus):
            self.assertAlmostEqual(point.taux * 100, attendu, delta=0.001)

    def test_prediction_sans_doublon(self):
        ptf = self._creer_portefeuille()
        ptf.action_predire_courbe()
        ptf.action_predire_courbe()
        self.assertEqual(len(ptf.taux_zero_ids), 7)  # 5 bootstrap + 2 IA

    def test_recalcul_du_bootstrap_efface_les_predictions(self):
        ptf = self._creer_portefeuille()
        ptf.action_predire_courbe()
        ptf.action_calculer_courbe()
        self.assertEqual(set(ptf.taux_zero_ids.mapped("origine")), {"bootstrap"})
        self.assertEqual(len(ptf.taux_zero_ids), 5)

    def test_prediction_impossible_avec_deux_points(self):
        ptf = self._creer_portefeuille(OBLIGATIONS[:2])
        with self.assertRaises(UserError):
            ptf.action_predire_courbe()

    def test_predictions_dans_l_horizon_fiable(self):
        """Aucune prédiction au-delà de l'horizon du modèle (5 ans observés + 2 ans)."""
        ptf = self._creer_portefeuille()
        ptf.action_predire_courbe()
        predits = ptf.taux_zero_ids.filtered(lambda t: t.origine == "ia")
        self.assertTrue(all(m <= 7 for m in predits.mapped("maturite")))
        # Taux plausibles : en décimal, entre 2 % et 6 %
        self.assertTrue(all(0.02 < t < 0.06 for t in predits.mapped("taux")))
