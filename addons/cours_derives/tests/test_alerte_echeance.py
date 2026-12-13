from datetime import timedelta

from odoo import fields
from odoo.tests.common import TransactionCase


class TestAlerteEcheance(TransactionCase):
    """Tâche planifiée : alerte des obligations qui échoient dans 30 jours ou moins."""

    def _obligation(self, nom, jours):
        aujourd_hui = fields.Date.context_today(self.env["cours.obligation"])
        return self.env["cours.obligation"].create({
            "name": nom, "nominal": 100.0, "taux_coupon": 2.0, "maturite": 1,
            "prix_marche": 99.5, "date_echeance": aujourd_hui + timedelta(days=jours),
        })

    def _activites(self, obligation):
        return self.env["mail.activity"].search([
            ("res_model", "=", "cours.obligation"), ("res_id", "=", obligation.id)])

    def _lancer_cron(self):
        return self.env["cours.obligation"]._cron_alerter_echeances()

    def test_alerte_a_20_jours(self):
        obligation = self._obligation("T-20J", 20)
        self._lancer_cron()
        activites = self._activites(obligation)
        self.assertEqual(len(activites), 1)
        self.assertIn("20 jour", activites.summary)
        self.assertTrue(obligation.alerte_envoyee)

    def test_pas_d_alerte_a_60_jours(self):
        obligation = self._obligation("T-60J", 60)
        self._lancer_cron()
        self.assertFalse(self._activites(obligation))
        self.assertFalse(obligation.alerte_envoyee)

    def test_limite_de_30_jours(self):
        dans_30 = self._obligation("T-30J", 30)
        dans_31 = self._obligation("T-31J", 31)
        self._lancer_cron()
        self.assertEqual(len(self._activites(dans_30)), 1)
        self.assertFalse(self._activites(dans_31))

    def test_obligation_deja_echue_ignoree(self):
        obligation = self._obligation("T-ECHUE", -5)
        self._lancer_cron()
        self.assertFalse(self._activites(obligation))

    def test_pas_de_doublon(self):
        obligation = self._obligation("T-DOUBLON", 10)
        self._lancer_cron()
        self._lancer_cron()
        self.assertEqual(len(self._activites(obligation)), 1)

    def test_nouvelle_echeance_reactive_l_alerte(self):
        obligation = self._obligation("T-REPORT", 20)
        self._lancer_cron()
        obligation.date_echeance = fields.Date.context_today(obligation) + timedelta(days=10)
        self.assertFalse(obligation.alerte_envoyee)
        self._lancer_cron()
        self.assertEqual(len(self._activites(obligation)), 2)

    def test_la_tache_planifiee_est_installee(self):
        cron = self.env.ref("cours_derives.ir_cron_alerte_echeance")
        self.assertTrue(cron.active)
        self.assertEqual(cron.interval_type, "days")
        self.assertEqual(cron.interval_number, 1)