
"""Modèle Odoo cours.obligation : une obligation à coupons annuels.

Les champs saisis (nominal, coupon, maturité, prix de marché) servent d'entrée.
Les indicateurs financiers sont calculés par src/pricing.py.
"""
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import ValidationError

from src import pricing

# Une obligation est signalée quand son échéance tombe dans les 30 prochains jours
SEUIL_ALERTE_JOURS = 30


class Obligation(models.Model):
    _name = "cours.obligation"
    _description = "Obligation à coupons annuels"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    # ---------- Champs saisis ----------
    name = fields.Char(string="Nom", required=True)
    nominal = fields.Float(string="Nominal", default=100.0, required=True)
    taux_coupon = fields.Float(
        string="Taux de coupon (%)",
        required=True,
        help="Exprimé en pourcentage : 2.5 signifie 2,5 %."
    )
    maturite = fields.Integer(string="Maturité (ans)", required=True)
    date_emission = fields.Date(string="Date d'émission")
    date_echeance = fields.Date(string="Date d'échéance")
    prix_marche = fields.Float(string="Prix de marché", required=True)

    portefeuille_id = fields.Many2one(
        "cours.portefeuille",
        string="Portefeuille",
        ondelete="set null"
    )

    # État de l'alerte d'échéance
    alerte_envoyee = fields.Boolean(
        string="Alerte d'échéance envoyée",
        default=False,
        copy=False,
        readonly=True
    )

    # ---------- Indicateurs financiers ----------
    ytm = fields.Float(
        string="YTM",
        digits=(16, 6),
        compute="_compute_indicateurs",
        store=True
    )
    duration = fields.Float(
        string="Duration de Macaulay (ans)",
        digits=(16, 4),
        compute="_compute_indicateurs",
        store=True
    )
    duration_modifiee = fields.Float(
        string="Duration modifiée",
        digits=(16, 4),
        compute="_compute_indicateurs",
        store=True
    )
    convexite = fields.Float(
        string="Convexité",
        digits=(16, 4),
        compute="_compute_indicateurs",
        store=True
    )

    jours_avant_echeance = fields.Integer(
        string="Jours avant échéance",
        compute="_compute_jours_avant_echeance"
    )

    # ---------- Calcul des indicateurs ----------
    @api.depends("nominal", "taux_coupon", "maturite", "prix_marche")
    def _compute_indicateurs(self):
        for rec in self:
            rec.ytm = 0.0
            rec.duration = 0.0
            rec.duration_modifiee = 0.0
            rec.convexite = 0.0

            # Les données invalides sont traitées par les contraintes
            if (
                rec.maturite <= 0
                or rec.prix_marche <= 0
                or rec.nominal <= 0
                or rec.taux_coupon < 0
            ):
                continue

            try:
                res = pricing.analyser_obligation(
                    rec.nominal,
                    rec.taux_coupon,
                    rec.maturite,
                    rec.prix_marche
                )
            except ValueError:
                # La contrainte _check_valeurs affichera le message adapté
                continue

            rec.ytm = res["ytm"] / 100.0
            rec.duration = res["duration"]
            rec.duration_modifiee = res["duration_modifiee"]
            rec.convexite = res["convexite"]

    # ---------- Calcul des jours avant échéance ----------
    @api.depends("date_echeance")
    def _compute_jours_avant_echeance(self):
        aujourd_hui = fields.Date.context_today(self)

        for rec in self:
            rec.jours_avant_echeance = (
                (rec.date_echeance - aujourd_hui).days
                if rec.date_echeance else 0
            )

    # ---------- Contraintes de validation ----------
    @api.constrains(
        "nominal",
        "taux_coupon",
        "maturite",
        "prix_marche",
        "date_emission",
        "date_echeance"
    )
    def _check_valeurs(self):
        for rec in self:

            if rec.maturite <= 0:
                raise ValidationError(
                    "La maturité doit être strictement positive."
                )

            if rec.prix_marche <= 0:
                raise ValidationError(
                    "Le prix de marché doit être strictement positif."
                )

            if rec.nominal <= 0:
                raise ValidationError(
                    "Le nominal doit être strictement positif."
                )

            if rec.taux_coupon < 0:
                raise ValidationError(
                    "Le taux de coupon ne peut pas être négatif."
                )

            # Vérification de la cohérence du prix de marché
            try:
                pricing.analyser_obligation(
                    rec.nominal,
                    rec.taux_coupon,
                    rec.maturite,
                    rec.prix_marche
                )
            except ValueError as exc:
                raise ValidationError(
                    f"Le prix de marché de « {rec.name} » "
                    f"({rec.prix_marche:g}) est incohérent avec "
                    f"son coupon ({rec.taux_coupon:g} %) et sa maturité "
                    f"({rec.maturite} an(s)) : aucun rendement entre "
                    f"0 % et 100 % ne correspond à ce prix."
                ) from exc

            # Vérification des dates
            if rec.date_emission and rec.date_echeance:

                if rec.date_echeance <= rec.date_emission:
                    raise ValidationError(
                        "La date d'échéance doit suivre la date d'émission."
                    )

                ecart_ans = (
                    (rec.date_echeance - rec.date_emission).days / 365.25
                )

                if abs(ecart_ans - rec.maturite) > 0.1:
                    raise ValidationError(
                        f"Dates incohérentes pour « {rec.name} » : "
                        f"la maturité est de {rec.maturite} an(s) "
                        f"mais l'émission et l'échéance sont séparées "
                        f"de {ecart_ans:.1f} an(s)."
                    )

    # ---------- Gestion des alertes ----------
    def write(self, vals):
        # Si la date d'échéance change, l'alerte est réactivée
        if "date_echeance" in vals and "alerte_envoyee" not in vals:
            vals = dict(vals, alerte_envoyee=False)

        return super().write(vals)

    # ---------- Tâche planifiée ----------
    @api.model
    def _cron_alerter_echeances(self):
        """Crée une activité pour les obligations arrivant à échéance
        dans les 30 prochains jours.
        """
        aujourd_hui = fields.Date.context_today(self)
        limite = aujourd_hui + timedelta(days=SEUIL_ALERTE_JOURS)

        a_alerter = self.search([
            ("date_echeance", ">=", aujourd_hui),
            ("date_echeance", "<=", limite),
            ("alerte_envoyee", "=", False),
        ])

        responsable = (
            self.env.ref("base.user_admin", raise_if_not_found=False)
            or self.env.user
        )

        for obligation in a_alerter:
            jours = (
                obligation.date_echeance - aujourd_hui
            ).days

            obligation.activity_schedule(
                "mail.mail_activity_data_todo",
                date_deadline=obligation.date_echeance,
                summary=f"Échéance dans {jours} jour(s) : {obligation.name}",
                note=(
                    f"L'obligation {obligation.name} arrive à échéance le "
                    f"{obligation.date_echeance} (dans {jours} jour(s))."
                ),
                user_id=responsable.id,
            )

        a_alerter.write({"alerte_envoyee": True})

        return len(a_alerter)
