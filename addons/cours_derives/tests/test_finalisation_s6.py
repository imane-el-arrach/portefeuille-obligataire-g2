from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestFinalisationS6(TransactionCase):
    """Semaine 6 : contrôles de cohérence des obligations, vue portefeuille, menu des courbes."""

    def _vals(self, **extra):
        vals = {"name": "T", "nominal": 100.0, "taux_coupon": 2.0, "maturite": 1,
                "prix_marche": 99.5}
        vals.update(extra)
        return vals

    def _creer(self, **extra):
        return self.env["cours.obligation"].create(self._vals(**extra))

    # ---------- Données invalides : messages clairs ----------
    def test_nominal_nul_refuse(self):
        with self.assertRaisesRegex(ValidationError, "nominal"):
            self._creer(nominal=0.0)

    def test_coupon_negatif_refuse(self):
        with self.assertRaisesRegex(ValidationError, "coupon"):
            self._creer(taux_coupon=-1.0)

    def test_prix_incoherent_message_explicite(self):
        with self.assertRaisesRegex(ValidationError, "incohérent"):
            self._creer(prix_marche=5000.0)

    def test_dates_incoherentes_avec_la_maturite(self):
        # maturité de 5 ans mais seulement 1 an entre l'émission et l'échéance
        with self.assertRaisesRegex(ValidationError, "Dates incohérentes"):
            self._creer(maturite=5, date_emission="2026-01-01", date_echeance="2027-01-01")

    def test_dates_coherentes_acceptees(self):
        obligation = self._creer(maturite=2, date_emission="2026-01-01",
                                 date_echeance="2028-01-01")
        self.assertTrue(obligation.id)

    def test_modifier_les_dates_vers_une_incoherence_refuse(self):
        obligation = self._creer(maturite=2, date_emission="2026-01-01",
                                 date_echeance="2028-01-01")
        with self.assertRaises(ValidationError):
            obligation.date_echeance = "2030-01-01"

    # ---------- Portefeuille et obligations ----------
    def test_nombre_d_obligations(self):
        ptf = self.env["cours.portefeuille"].create({
            "name": "PTF-NB",
            "obligation_ids": [Command.create(self._vals(name="A", maturite=1)),
                               Command.create(self._vals(name="B", maturite=2,
                                                         prix_marche=99.0))],
        })
        self.assertEqual(ptf.nb_obligations, 2)
        ptf.obligation_ids[0].unlink()
        self.assertEqual(ptf.nb_obligations, 1)

    def test_supprimer_un_portefeuille_garde_les_obligations(self):
        ptf = self.env["cours.portefeuille"].create({
            "name": "PTF-SUPPR",
            "obligation_ids": [Command.create(self._vals(name="ORPHELINE"))],
        })
        obligation = ptf.obligation_ids
        ptf.unlink()
        self.assertTrue(obligation.exists())
        self.assertFalse(obligation.portefeuille_id)

    def test_supprimer_un_portefeuille_supprime_sa_courbe(self):
        ptf = self.env["cours.portefeuille"].create({
            "name": "PTF-COURBE",
            "obligation_ids": [Command.create(self._vals(name="C"))],
        })
        ptf.action_calculer_courbe()
        point = ptf.taux_zero_ids
        self.assertEqual(len(point), 1)
        ptf.unlink()
        self.assertFalse(point.exists())

    # ---------- Menu et recherche des courbes ----------
    def test_menu_des_courbes_zero_coupon(self):
        action = self.env.ref("cours_derives.action_taux_zero")
        self.assertEqual(action.res_model, "cours.taux_zero")
        self.assertTrue(self.env.ref("cours_derives.menu_taux_zero"))

    def test_recherche_par_origine(self):
        ptf = self.env["cours.portefeuille"].create({
            "name": "PTF-IA",
            "obligation_ids": [
                Command.create(self._vals(name="O1", maturite=1, prix_marche=99.5)),
                Command.create(self._vals(name="O2", maturite=2, taux_coupon=2.5,
                                          prix_marche=99.0)),
                Command.create(self._vals(name="O3", maturite=3, taux_coupon=3.0,
                                          prix_marche=98.8)),
            ],
        })
        ptf.action_predire_courbe()
        Point = self.env["cours.taux_zero"]
        predits = Point.search([("portefeuille_id", "=", ptf.id), ("origine", "=", "ia")])
        observes = Point.search([("portefeuille_id", "=", ptf.id), ("origine", "=", "bootstrap")])
        self.assertEqual(len(observes), 3)
        # La prédiction suit la dernière maturité observée (3 ans) : 4 et 5 ans
        self.assertEqual(sorted(predits.mapped("maturite")), [4, 5])

    def test_prediction_adaptee_a_un_portefeuille_court(self):
        ptf = self.env["cours.portefeuille"].create({
            "name": "PTF-COURT",
            "obligation_ids": [
                Command.create(self._vals(name="P1", maturite=1, prix_marche=99.5)),
                Command.create(self._vals(name="P2", maturite=2, taux_coupon=2.5,
                                          prix_marche=99.0)),
                Command.create(self._vals(name="P3", maturite=3, taux_coupon=3.0,
                                          prix_marche=98.8)),
            ],
        })
        action = ptf.action_predire_courbe()
        self.assertIn("4 et 5 ans", action["params"]["message"])