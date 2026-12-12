"""Modèle Odoo cours.portefeuille : un ensemble d'obligations et sa courbe zéro-coupon.

Convention du projet : une unité de chaque obligation (comme dans le prototype de la S2).
Les calculs financiers restent dans src/pricing.py.
"""
from odoo import Command, api, fields, models
from odoo.exceptions import UserError

from src import pricing  # disponible grâce au volume ./src et à PYTHONPATH (docker-compose)


class Portefeuille(models.Model):
    _name = "cours.portefeuille"
    _description = "Portefeuille d'obligations"

    name = fields.Char(string="Nom", required=True)
    obligation_ids = fields.One2many("cours.obligation", "portefeuille_id",
                                     string="Obligations")
    taux_zero_ids = fields.One2many("cours.taux_zero", "portefeuille_id",
                                    string="Courbe zéro-coupon")

    # Indicateurs calculés à partir des obligations du portefeuille
    valeur_totale = fields.Float(string="Valeur de marché", digits=(16, 4),
                                 compute="_compute_indicateurs", store=True)
    duration = fields.Float(string="Duration de Macaulay (ans)", digits=(16, 4),
                            compute="_compute_indicateurs", store=True)
    duration_modifiee = fields.Float(string="Duration modifiée", digits=(16, 4),
                                     compute="_compute_indicateurs", store=True)

    @api.depends("obligation_ids.prix_marche", "obligation_ids.duration",
                 "obligation_ids.duration_modifiee")
    def _compute_indicateurs(self):
        for rec in self:
            valeurs = rec.obligation_ids.mapped("prix_marche")
            rec.valeur_totale = sum(valeurs)
            if rec.valeur_totale > 0:
                # Moyenne des durations pondérée par les valeurs de marché
                rec.duration = pricing.duration_portefeuille(
                    rec.obligation_ids.mapped("duration"), valeurs)
                rec.duration_modifiee = pricing.duration_portefeuille(
                    rec.obligation_ids.mapped("duration_modifiee"), valeurs)
            else:
                rec.duration = rec.duration_modifiee = 0.0

    def action_calculer_courbe(self):
        """Bouton : reconstruit la courbe zéro-coupon par bootstrap (une obligation par maturité)."""
        for rec in self:
            obligations = rec.obligation_ids
            if not obligations:
                raise UserError("Ce portefeuille ne contient aucune obligation.")
            maturites = obligations.mapped("maturite")
            if len(set(maturites)) != len(maturites):
                raise UserError("Le bootstrap demande une seule obligation par maturité.")
            nominaux = set(obligations.mapped("nominal"))
            if len(nominaux) != 1:
                raise UserError("Le bootstrap demande un nominal identique pour toutes les obligations.")
            nominal = nominaux.pop()
            # Format attendu par pricing.bootstrap : (maturité, coupon en montant, prix de marché)
            bonds = [(o.maturite, o.taux_coupon / 100.0 * o.nominal, o.prix_marche)
                     for o in obligations]
            try:
                z = pricing.bootstrap(bonds, N=nominal)
            except ValueError as exc:
                raise UserError(f"Bootstrap impossible : {exc}") from exc
            facteurs = pricing.discount_factors(z)
            forwards = pricing.taux_forward(z)
            rec.taux_zero_ids = [Command.clear()] + [
                Command.create({
                    "maturite": n,
                    "taux": z[n],
                    "facteur_actualisation": facteurs[n],
                    "taux_forward": forwards[(n - 1, n)],
                })
                for n in sorted(z)
            ]
        return True
