"""Modèle Odoo cours.taux_zero : un point de la courbe zéro-coupon (résultat du bootstrap)."""
from odoo import fields, models


class TauxZero(models.Model):
    _name = "cours.taux_zero"
    _description = "Taux zéro-coupon (bootstrap)"
    _order = "maturite"

    portefeuille_id = fields.Many2one("cours.portefeuille", string="Portefeuille",
                                      required=True, ondelete="cascade")
    maturite = fields.Integer(string="Maturité (ans)", required=True)
    # Taux en décimal (0.025126 pour 2,5126 %), affichés en % par la vue
    taux = fields.Float(string="Taux zéro-coupon", digits=(16, 6))
    facteur_actualisation = fields.Float(string="Facteur d'actualisation", digits=(16, 6))
    taux_forward = fields.Float(string="Taux forward", digits=(16, 6))
    date_calcul = fields.Date(string="Date du calcul", default=fields.Date.context_today)
    # bootstrap = point calculé à partir des prix ; ia = point prédit par le modèle (extrapolation)
    origine = fields.Selection([("bootstrap", "Bootstrap"), ("ia", "Prédiction IA")],
                               string="Origine", default="bootstrap", required=True)
