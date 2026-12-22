from datetime import timedelta

from odoo import Command, fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests.common import TransactionCase

OBLIGATIONS = [
    ("OBL-1A", 1, 2.0, 99.5),
    ("OBL-2A", 2, 2.5, 99.0),
    ("OBL-3A", 3, 3.0, 98.8),
    ("OBL-4A", 4, 3.3, 98.5),
    ("OBL-5A", 5, 3.5, 98.0),
]


class TestValidationS6(TransactionCase):
    """Semaine 6 : donnees invalides, messages d'erreur et cas limites de l'alerte d'echeance."""

    def setUp(self):
        super().setUp()
        self.Obligation = self.env["cours.obligation"]
        self.aujourd_hui = fields.Date.context_today(self.Obligation)

    # ---------- Outils ----------
    def _obligation(self, nom="T", jours=None, **extra):
        vals = {"name": nom, "nominal": 100.0, "taux_coupon": 2.0, "maturite": 1,
                "prix_marche": 99.5}
        if jours is not None:
            vals["date_echeance"] = self.aujourd_hui + timedelta(days=jours)
        vals.update(extra)
        return self.Obligation.create(vals)

    def _activites(self, obligation):
        return self.env["mail.activity"].search([
            ("res_model", "=", "cours.obligation"), ("res_id", "=", obligation.id)])

    def _cron(self):
        return self.Obligation._cron_alerter_echeances()

    def _portefeuille(self, obligations=OBLIGATIONS, nominal=100.0):
        return self.env["cours.portefeuille"].create({
            "name": "PTF-S6",
            "obligation_ids": [
                Command.create({"name": nom, "nominal": nominal, "taux_coupon": coupon,
                                "maturite": maturite, "prix_marche": prix})
                for nom, maturite, coupon, prix in obligations
            ],
        })

    # ---------- Donnees invalides : obligation ----------
    def test_maturite_negative_refusee(self):
        with self.assertRaises(ValidationError):
            self._obligation("MAT-NEG", maturite=-3)

    def test_maturite_nulle_refusee(self):
        with self.assertRaises(ValidationError):
            self._obligation("MAT-0", maturite=0)

    def test_prix_negatif_refuse(self):
        with self.assertRaises(ValidationError):
            self._obligation("PRIX-NEG", prix_marche=-10.0)

    def test_prix_nul_refuse(self):
        with self.assertRaises(ValidationError):
            self._obligation("PRIX-0", prix_marche=0.0)

    def test_echeance_avant_emission_refusee(self):
        with self.assertRaises(ValidationError):
            self._obligation(
                "DATES", date_emission=self.aujourd_hui,
                date_echeance=self.aujourd_hui - timedelta(days=10))

    def test_modification_vers_un_prix_invalide_refusee(self):
        obligation = self._obligation("MODIF")
        with self.assertRaises(ValidationError):
            obligation.prix_marche = -5.0

    # ---------- Donnees invalides : portefeuille ----------
    def test_courbe_refusee_si_deux_obligations_meme_maturite(self):
        ptf = self._portefeuille(OBLIGATIONS + [("OBL-DOUBLON", 3, 3.0, 98.0)])
        with self.assertRaises(UserError):
            ptf.action_calculer_courbe()

    def test_courbe_refusee_si_nominaux_differents(self):
        ptf = self._portefeuille(OBLIGATIONS[:2])
        # Nominal et prix changent ensemble pour que le YTM reste calculable
        ptf.obligation_ids[0].write({"nominal": 200.0, "prix_marche": 199.0})
        with self.assertRaises(UserError):
            ptf.action_calculer_courbe()

    def test_prediction_refusee_sur_portefeuille_vide(self):
        ptf = self.env["cours.portefeuille"].create({"name": "VIDE"})
        with self.assertRaises(UserError):
            ptf.action_predire_courbe()

    def test_prediction_refusee_sans_maturite_intermediaire(self):
        """Sans obligation a 2 ans, le bootstrap echoue : la prediction aussi."""
        ptf = self._portefeuille([OBLIGATIONS[0], OBLIGATIONS[2], OBLIGATIONS[3], OBLIGATIONS[4]])
        with self.assertRaises(UserError):
            ptf.action_predire_courbe()

    def test_aucun_point_cree_apres_une_erreur(self):
        ptf = self._portefeuille(OBLIGATIONS[:2] + [("OBL-DOUBLON", 2, 2.5, 99.0)])
        with self.assertRaises(UserError):
            ptf.action_calculer_courbe()
        self.assertFalse(ptf.taux_zero_ids)

    # ---------- Alerte d'echeance : cas limites ----------
    def test_obligation_sans_date_d_echeance_ignoree(self):
        obligation = self._obligation("SANS-DATE")
        self._cron()
        self.assertFalse(self._activites(obligation))
        self.assertFalse(obligation.alerte_envoyee)

    def test_le_cron_renvoie_le_nombre_d_alertes(self):
        self._cron()  # alerte d'abord les obligations de demonstration
        self._obligation("A", jours=5)
        self._obligation("B", jours=15)
        self._obligation("C", jours=90)
        self.assertEqual(self._cron(), 2)
        self.assertEqual(self._cron(), 0)

    def test_echeance_aujourd_hui_alertee(self):
        obligation = self._obligation("AUJOURD-HUI", jours=0)
        self._cron()
        self.assertEqual(len(self._activites(obligation)), 1)

    def test_l_activite_est_assignee_a_l_admin_avec_la_bonne_date(self):
        obligation = self._obligation("ACTIVITE", jours=12)
        self._cron()
        activite = self._activites(obligation)
        self.assertEqual(activite.user_id, self.env.ref("base.user_admin"))
        self.assertEqual(activite.date_deadline, obligation.date_echeance)

    def test_modifier_un_autre_champ_ne_reactive_pas_l_alerte(self):
        obligation = self._obligation("AUTRE-CHAMP", jours=10)
        self._cron()
        obligation.prix_marche = 99.0
        self.assertTrue(obligation.alerte_envoyee)
        self._cron()
        self.assertEqual(len(self._activites(obligation)), 1)

    def test_report_au_dela_de_30_jours_puis_retour(self):
        obligation = self._obligation("REPORT-LOIN", jours=10)
        self._cron()
        # Reportee a 90 jours : l'alerte est reactivee mais rien n'est envoye pour l'instant
        obligation.date_echeance = self.aujourd_hui + timedelta(days=90)
        self.assertFalse(obligation.alerte_envoyee)
        self._cron()
        self.assertEqual(len(self._activites(obligation)), 1)
        # Ramenee a 8 jours : nouvelle alerte
        obligation.date_echeance = self.aujourd_hui + timedelta(days=8)
        self._cron()
        self.assertEqual(len(self._activites(obligation)), 2)

    def test_une_copie_n_herite_pas_de_l_alerte_envoyee(self):
        obligation = self._obligation("ORIGINAL", jours=10)
        self._cron()
        copie = obligation.copy({"name": "COPIE"})
        self.assertFalse(copie.alerte_envoyee)
