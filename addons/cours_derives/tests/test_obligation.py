from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError


class TestObligation(TransactionCase):

    def setUp(self):
        super().setUp()
        self.Obligation = self.env['cours.obligation']

    def test_ytm_obligation_1_an(self):
        """Vérifier le YTM d'une obligation à 1 an."""

        obligation = self.Obligation.create({
            'name': 'OBL-1A',
            'nominal': 100.0,
            'taux_coupon': 2.0,
            'maturite': 1,
            'prix_marche': 99.5,
        })

        self.assertAlmostEqual(
            obligation.ytm * 100,
            2.5126,
            delta=0.001
        )

    def test_ytm_obligation_5_ans(self):
        """Vérifier le YTM d'une obligation à 5 ans."""

        obligation = self.Obligation.create({
            'name': 'OBL-5A',
            'nominal': 100.0,
            'taux_coupon': 3.5,
            'maturite': 5,
            'prix_marche': 98.0,
        })

        self.assertAlmostEqual(
            obligation.ytm * 100,
            3.9486,
            delta=0.001
        )

    def test_convexite_obligation_5_ans(self):
        """Vérifier la convexité d'une obligation à 5 ans."""

        obligation = self.Obligation.create({
            'name': 'OBL-5A',
            'nominal': 100.0,
            'taux_coupon': 3.5,
            'maturite': 5,
            'prix_marche': 98.0,
        })

        self.assertAlmostEqual(
            obligation.convexite,
            25.33,
            delta=0.01
        )

    def test_prix_incoherent(self):
        """Vérifier le rejet d'un prix incohérent."""

        with self.assertRaises(ValidationError):
            self.Obligation.create({
                'name': 'OBL-INVALIDE',
                'nominal': 100.0,
                'taux_coupon': 2.0,
                'maturite': 1,
                'prix_marche': -10.0,
            })