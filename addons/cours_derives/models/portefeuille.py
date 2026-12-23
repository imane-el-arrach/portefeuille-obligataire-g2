"""Modèle Odoo cours.portefeuille : un ensemble d'obligations et sa courbe zéro-coupon.

Convention du projet : une unité de chaque obligation (comme dans le prototype de la S2).
Les calculs financiers restent dans src/pricing.py (Quant) et src/courbe.py (IA) :
ce modèle ne fait que transformer les enregistrements Odoo en données pour ces fonctions,
puis stocker les résultats.

Unités : src/pricing.py renvoie les taux en POURCENTAGE ; Odoo stocke les taux en
DÉCIMAL (0.025126 pour 2,5126 %) et les affiche en % avec widget="percentage".
src/courbe.py travaille déjà en décimal.
"""
from odoo import Command, api, fields, models
from odoo.exceptions import UserError, ValidationError

# disponibles grâce au volume ./src et à PYTHONPATH (docker-compose)
from src import courbe as courbe_ia
from src import pricing

# Maturités (ans) prédites par le modèle d'IA. Hors de l'intervalle 1-5 ans observé :
# ce sont des extrapolations, donc fragiles (voir le notebook 03 d'Ikram).
# Limitées à 7 ans = horizon_max du modèle (5 ans observés + 2 ans de marge) : au-delà,
# le polynôme de degré 2 redescend (3,7 % à 10 ans) puis devient négatif (voir src/courbe.py).
# Nombre d'années prédites au-delà de la dernière maturité observée (ici 6 et 7 ans pour
# un portefeuille de 1 à 5 ans). Reste dans l'horizon fiable de src/courbe.py
# (maturité maximale observée + MARGE_EXTRAPOLATION = 2 ans).
ANNEES_PREDITES = 2


class Portefeuille(models.Model):
    _name = "cours.portefeuille"
    _description = "Portefeuille d'obligations"

    name = fields.Char(string="Nom", required=True)
    obligation_ids = fields.One2many("cours.obligation", "portefeuille_id",
                                     string="Obligations")
    taux_zero_ids = fields.One2many("cours.taux_zero", "portefeuille_id",
                                    string="Courbe zéro-coupon")

    nb_obligations = fields.Integer(string="Nombre d'obligations",
                                    compute="_compute_nb_obligations")

    # Indicateurs calculés à partir des obligations du portefeuille
    valeur_totale = fields.Float(string="Valeur de marché", digits=(16, 4),
                                 compute="_compute_indicateurs", store=True)
    duration = fields.Float(string="Duration de Macaulay (ans)", digits=(16, 4),
                            compute="_compute_indicateurs", store=True)
    duration_modifiee = fields.Float(string="Duration modifiée", digits=(16, 4),
                                     compute="_compute_indicateurs", store=True)

    # ---------- Outils ----------
    @staticmethod
    def _lignes_pricing(obligations):
        """Obligations Odoo -> liste de dicts attendue par src/pricing.py (taux en %)."""
        return [{
            "nominal": o.nominal,
            "taux_coupon_pct": o.taux_coupon,
            "maturite": o.maturite,
            "prix_marche": o.prix_marche,
        } for o in obligations]

    @staticmethod
    def _notification(titre, message, type_="success"):
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {"title": titre, "message": message, "type": type_, "sticky": False},
        }

    @api.depends("obligation_ids")
    def _compute_nb_obligations(self):
        for rec in self:
            rec.nb_obligations = len(rec.obligation_ids)

    # ---------- Indicateurs du portefeuille ----------
    @api.depends("obligation_ids.nominal", "obligation_ids.taux_coupon",
                 "obligation_ids.maturite", "obligation_ids.prix_marche")
    def _compute_indicateurs(self):
        for rec in self:
            rec.valeur_totale = rec.duration = rec.duration_modifiee = 0.0
            # On ignore les lignes en cours de saisie (prix ou maturité encore à 0)
            valides = rec.obligation_ids.filtered(
                lambda o: o.maturite > 0 and o.prix_marche > 0 and o.nominal > 0)
            if not valides:
                continue
            try:
                # Un seul appel : valeur totale, duration de Macaulay et duration modifiée
                res = pricing.analyser_portefeuille(self._lignes_pricing(valides))
            except ValueError as exc:
                raise ValidationError(
                    f"Impossible de calculer les indicateurs de « {rec.name} » : {exc}"
                ) from exc
            rec.valeur_totale = res["valeur_totale"]
            rec.duration = res["duration"]
            rec.duration_modifiee = res["duration_modifiee"]

    def action_calculer_indicateurs(self):
        """Bouton : recalcule valeur totale, duration de Macaulay et duration modifiée."""
        self._compute_indicateurs()
        if len(self) == 1:
            message = (f"Valeur : {self.valeur_totale:.4f} | "
                       f"Duration de Macaulay : {self.duration:.4f} ans | "
                       f"Duration modifiée : {self.duration_modifiee:.4f}")
        else:
            message = f"Indicateurs recalculés pour {len(self)} portefeuilles."
        return self._notification("Indicateurs calculés", message)

    # ---------- Courbe zéro-coupon (bootstrap) ----------
    def action_calculer_courbe(self):
        """Bouton : reconstruit la courbe zéro-coupon par bootstrap (une obligation par maturité)."""
        for rec in self:
            obligations = rec.obligation_ids
            if not obligations:
                raise UserError("Ce portefeuille ne contient aucune obligation.")
            maturites = obligations.mapped("maturite")
            if len(set(maturites)) != len(maturites):
                raise UserError("Le bootstrap demande une seule obligation par maturité.")
            try:
                # Un seul appel : taux zéro-coupon, facteurs d'actualisation, taux forward
                points = pricing.courbe_zero_coupon(self._lignes_pricing(obligations))
            except ValueError as exc:
                raise UserError(f"Bootstrap impossible : {exc}") from exc
            # Remplace toute l'ancienne courbe (bootstrap et prédictions IA)
            rec.taux_zero_ids = [Command.clear()] + [
                Command.create({
                    "maturite": p["maturite"],
                    "taux": p["taux_zc"] / 100.0,            # % -> décimal
                    "facteur_actualisation": p["facteur_actualisation"],
                    "taux_forward": p["taux_forward"] / 100.0,  # % -> décimal
                    "origine": "bootstrap",
                })
                for p in points
            ]
        return True

    # ---------- Prédiction par le modèle d'IA ----------
    def action_predire_courbe(self):
        """Bouton : ajuste un polynôme de degré 2 sur la courbe zéro-coupon (src/courbe.py)
        et prédit les taux des ANNEES_PREDITES années qui suivent la dernière maturité observée."""
        for rec in self:
            if not rec.taux_zero_ids.filtered(lambda t: t.origine == "bootstrap"):
                rec.action_calculer_courbe()
            observes = rec.taux_zero_ids.filtered(
                lambda t: t.origine == "bootstrap").sorted("maturite")
            maturites_predites = []
            try:
                dernier = max(observes.mapped("maturite"))
                maturites_predites = [dernier + k for k in range(1, ANNEES_PREDITES + 1)]
                modele = courbe_ia.ajuster_courbe(
                    observes.mapped("maturite"), observes.mapped("taux"),
                    methode="polynome", degre=2)
                taux_predits = courbe_ia.predire_taux_borne(modele, maturites_predites)
            except ValueError as exc:
                raise UserError(f"Prédiction impossible : {exc}") from exc

            facteurs = {t.maturite: t.facteur_actualisation for t in observes}
            commandes = [Command.unlink(t.id)
                         for t in rec.taux_zero_ids.filtered(lambda t: t.origine == "ia")]
            for maturite, taux in zip(maturites_predites, taux_predits):
                taux = float(taux)
                facteurs[maturite] = 1.0 / (1.0 + taux) ** maturite
                precedent = facteurs.get(maturite - 1)
                forward = precedent / facteurs[maturite] - 1.0 if precedent else 0.0
                commandes.append(Command.create({
                    "maturite": maturite,
                    "taux": taux,                      # déjà en décimal
                    "facteur_actualisation": facteurs[maturite],
                    "taux_forward": forward,
                    "origine": "ia",
                }))
            rec.taux_zero_ids = commandes
        return self._notification(
            "Courbe prédite par l'IA",
            f"Taux prédits pour {' et '.join(str(m) for m in maturites_predites)} ans. "
            f"Attention : extrapolation à partir de {len(observes)} points seulement, "
            f"donc fragile.",
            type_="warning",
        )