"""Modèle Odoo cours.obligation : une obligation à coupons annuels.

Les champs saisis (nominal, coupon, maturité, prix de marché) servent d'entrée.
Les indicateurs financiers (YTM, durations, convexité) sont calculés par le code
Python du projet (src/pricing.py), le même que celui testé par pytest.
"""
from odoo import api, fields, models
from odoo.exceptions import ValidationError

from src import pricing  # disponible grâce au volume ./src et à PYTHONPATH (docker-compose)


class Obligation(models.Model):
    _name = "cours.obligation"
    _description = "Obligation à coupons annuels"

    # ---------- Champs saisis ----------
    name = fields.Char(string="Nom", required=True)
    nominal = fields.Float(string="Nominal", default=100.0, required=True)
    taux_coupon = fields.Float(string="Taux de coupon (%)", required=True,
                               help="Exprimé en pourcentage : 2.5 signifie 2,5 %.")
    maturite = fields.Integer(string="Maturité (ans)", required=True)
    date_emission = fields.Date(string="Date d'émission")
    date_echeance = fields.Date(string="Date d'échéance")
    prix_marche = fields.Float(string="Prix de marché", required=True)
    portefeuille_id = fields.Many2one("cours.portefeuille", string="Portefeuille",
                                      ondelete="set null")

    # ---------- Champs calculés et stockés (comme F0 dans cours.forward) ----------
    ytm = fields.Float(string="YTM", digits=(16, 6),
                       compute="_compute_indicateurs", store=True,
                       help="Rendement actuariel, en décimal (0.025 = 2,5 %).")
    duration = fields.Float(string="Duration de Macaulay (ans)", digits=(16, 4),
                            compute="_compute_indicateurs", store=True)
    duration_modifiee = fields.Float(string="Duration modifiée", digits=(16, 4),
                                     compute="_compute_indicateurs", store=True)
    convexite = fields.Float(string="Convexité", digits=(16, 4),
                             compute="_compute_indicateurs", store=True)

    # Non stocké : dépend de la date du jour, une valeur stockée deviendrait fausse demain.
    jours_avant_echeance = fields.Integer(string="Jours avant échéance",
                                          compute="_compute_jours_avant_echeance")

    # ---------- Calculs ----------
    @api.depends("nominal", "taux_coupon", "maturite", "prix_marche")
    def _compute_indicateurs(self):
        for rec in self:
            # Valeurs par défaut : évite une erreur sur un enregistrement en cours de saisie
            rec.ytm = rec.duration = rec.duration_modifiee = rec.convexite = 0.0
            if rec.maturite <= 0 or rec.prix_marche <= 0 or rec.nominal <= 0:
                continue
            try:
                # Un seul appel : tout le calcul financier est dans src/pricing.py
                res = pricing.analyser_obligation(
                    rec.nominal, rec.taux_coupon, rec.maturite, rec.prix_marche
                )
            except ValueError as exc:
                raise ValidationError(
                    f"Impossible de calculer le YTM de « {rec.name} » : prix de marché "
                    f"incohérent (la bissection cherche y dans [0 ; 100 %]).\n{exc}"
                ) from exc
            # analyser_obligation renvoie le YTM en % ; Odoo le stocke en décimal
            # (affiché en % par le widget "percentage").
            rec.ytm = res["ytm"] / 100.0
            rec.duration = res["duration"]
            rec.duration_modifiee = res["duration_modifiee"]
            rec.convexite = res["convexite"]

    @api.depends("date_echeance")
    def _compute_jours_avant_echeance(self):
        aujourd_hui = fields.Date.context_today(self)
        for rec in self:
            rec.jours_avant_echeance = (
                (rec.date_echeance - aujourd_hui).days if rec.date_echeance else 0
            )

    # ---------- Contraintes ----------
    @api.constrains("maturite", "prix_marche", "date_emission", "date_echeance")
    def _check_valeurs(self):
        for rec in self:
            if rec.maturite <= 0:
                raise ValidationError("La maturité doit être strictement positive.")
            if rec.prix_marche <= 0:
                raise ValidationError("Le prix de marché doit être strictement positif.")
            if rec.date_emission and rec.date_echeance and rec.date_echeance <= rec.date_emission:
                raise ValidationError("La date d'échéance doit suivre la date d'émission.")
