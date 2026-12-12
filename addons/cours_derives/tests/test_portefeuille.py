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


class TestPortefeuille(TransactionCase):

    def _creer_portefeuille(self, obligations=OBLIGATIONS):
        return self.env["cours.portefeuille"].create({
            "name": "PTF-TEST",
            "obligation_ids": [
                Command.create({
                    "name": nom, "nominal": 100.0, "taux_coupon": coupon,
                    "maturite": maturite, "prix_marche": prix,
                })
                for nom, maturite, coupon, prix in obligations
            ],
        })

    def test_indicateurs_portefeuille(self):
        """Valeur et durations identiques au rapport de la semaine 2."""
        ptf = self._creer_portefeuille()
        self.assertAlmostEqual(ptf.valeur_totale, 493.8, places=4)
        self.assertAlmostEqual(ptf.duration, 2.8672, delta=0.001)
        self.assertAlmostEqual(ptf.duration_modifiee, 2.7689, delta=0.001)

    def test_courbe_zero_coupon(self):
        """Le bouton crée 5 points dont les taux sont ceux du bootstrap (stockés en décimal)."""
        ptf = self._creer_portefeuille()
        ptf.action_calculer_courbe()
        points = ptf.taux_zero_ids.sorted("maturite")
        self.assertEqual(len(points), 5)
        attendus = [2.5126, 3.0292, 3.4454, 3.7397, 3.9914]
        for point, attendu in zip(points, attendus):
            self.assertAlmostEqual(point.taux * 100, attendu, delta=0.001)

    def test_courbe_recalculee_sans_doublon(self):
        """Relancer le bouton remplace l'ancienne courbe au lieu de l'allonger."""
        ptf = self._creer_portefeuille()
        ptf.action_calculer_courbe()
        ptf.action_calculer_courbe()
        self.assertEqual(len(ptf.taux_zero_ids), 5)

    def test_portefeuille_vide(self):
        ptf = self.env["cours.portefeuille"].create({"name": "VIDE"})
        self.assertEqual(ptf.valeur_totale, 0.0)
        with self.assertRaises(UserError):
            ptf.action_calculer_courbe()

    def test_maturite_manquante(self):
        """Sans obligation à 2 ans, le bootstrap est impossible : message clair."""
        ptf = self._creer_portefeuille([OBLIGATIONS[0], OBLIGATIONS[2]])
        with self.assertRaises(UserError):
            ptf.action_calculer_courbe()
