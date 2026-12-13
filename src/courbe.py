"""Ajustement et prediction de la courbe des taux zero-coupon.

Les taux sont manipules en DECIMAL (ex. 0.035 = 3.5 %).
Les maturites sont exprimees en annees.
Le module ne depend que de NumPy et SciPy.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable
import numpy as np
from scipy.interpolate import CubicSpline

DEFAULT_MODEL_PATH = Path(__file__).resolve().parents[1] / "models_ia" / "courbe.npz"


def _validate_data(maturites: Iterable[float], taux: Iterable[float], minimum: int = 2):
    x = np.asarray(maturites, dtype=float)
    y = np.asarray(taux, dtype=float)
    if x.ndim != 1 or y.ndim != 1 or x.size != y.size:
        raise ValueError("maturites et taux doivent etre deux tableaux 1D de meme longueur")
    if x.size < minimum:
        raise ValueError(f"Au moins {minimum} observations sont necessaires")
    if not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):
        raise ValueError("Les donnees doivent etre finies")
    if np.any(x <= 0):
        raise ValueError("Les maturites doivent etre strictement positives")
    order = np.argsort(x)
    x, y = x[order], y[order]
    if np.any(np.diff(x) <= 0):
        raise ValueError("Les maturites doivent etre uniques")
    return x, y


def ajuster_courbe(maturites: Iterable[float], taux: Iterable[float],
                    methode: str = "polynome", degre: int = 2) -> dict:
    """Ajuste une courbe.

    Args:
        maturites: maturites en annees.
        taux: taux zero-coupon en decimal (0.035 = 3.5 %).
        methode: ``polynome`` (par defaut) ou ``spline``.
        degre: degre du polynome; ignore pour une spline.

    Returns:
        Dictionnaire de parametres serialisable avec NumPy.
    """
    minimum = degre + 1 if methode == "polynome" else 2
    x, y = _validate_data(maturites, taux, minimum=minimum)
    if methode == "polynome":
        if not isinstance(degre, int) or degre < 1:
            raise ValueError("degre doit etre un entier >= 1")
        centre = float((x.min() + x.max()) / 2.0)
        echelle = float((x.max() - x.min()) / 2.0)
        if echelle == 0:
            raise ValueError("Impossible d'ajuster avec une seule maturite distincte")
        x_norm = (x - centre) / echelle
        coefficients = np.polynomial.polynomial.polyfit(x_norm, y, degre)
        return {
            "methode": "polynome", "degre": degre,
            "coefficients": np.asarray(coefficients, dtype=float),
            "centre": centre, "echelle": echelle,
            "maturite_min": float(x.min()), "maturite_max": float(x.max()),
        }
    if methode == "spline":
        # La spline est construite sur les points observes et reconstituee au chargement.
        return {
            "methode": "spline", "maturites": x.copy(), "taux": y.copy(),
            "maturite_min": float(x.min()), "maturite_max": float(x.max()),
        }
    raise ValueError("methode doit etre 'polynome' ou 'spline'")


def predire_taux(modele: dict, maturites: Iterable[float] | float):
    """Predire les taux (en decimal) pour une ou plusieurs maturites (annees)."""
    x = np.asarray(maturites, dtype=float)
    if not np.all(np.isfinite(x)) or np.any(x <= 0):
        raise ValueError("Les maturites a predire doivent etre finies et positives")
    if modele.get("methode") == "polynome":
        xn = (x - float(modele["centre"])) / float(modele["echelle"])
        result = np.polynomial.polynomial.polyval(xn, modele["coefficients"])
    elif modele.get("methode") == "spline":
        spline = CubicSpline(modele["maturites"], modele["taux"], extrapolate=True)
        result = spline(x)
    else:
        raise ValueError("Type de modele inconnu")
    if np.ndim(result) == 0:
        return float(result)
    return np.asarray(result, dtype=float)


def sauvegarder_modele(modele: dict, chemin: str | Path = DEFAULT_MODEL_PATH) -> Path:
    """Sauvegarde les parametres sans pickle (format NPZ portable)."""
    path = Path(chemin)
    path.parent.mkdir(parents=True, exist_ok=True)
    methode = str(modele["methode"])
    payload = {"methode": np.asarray(methode),
               "maturite_min": np.asarray(modele["maturite_min"]),
               "maturite_max": np.asarray(modele["maturite_max"])}
    if methode == "polynome":
        payload.update({"degre": np.asarray(modele["degre"]),
                        "coefficients": np.asarray(modele["coefficients"]),
                        "centre": np.asarray(modele["centre"]),
                        "echelle": np.asarray(modele["echelle"])})
    elif methode == "spline":
        payload.update({"maturites": np.asarray(modele["maturites"]),
                        "taux": np.asarray(modele["taux"])})
    else:
        raise ValueError("Type de modele inconnu")
    np.savez_compressed(path, **payload)
    return path


def charger_modele(chemin: str | Path = DEFAULT_MODEL_PATH) -> dict:
    """Recharge un modele NPZ sauvegarde par sauvegarder_modele()."""
    path = Path(chemin)
    with np.load(path, allow_pickle=False) as data:
        methode = str(data["methode"].item())
        modele = {"methode": methode,
                  "maturite_min": float(data["maturite_min"]),
                  "maturite_max": float(data["maturite_max"])}
        if methode == "polynome":
            modele.update({"degre": int(data["degre"]),
                           "coefficients": data["coefficients"].astype(float),
                           "centre": float(data["centre"]),
                           "echelle": float(data["echelle"])})
        elif methode == "spline":
            modele.update({"maturites": data["maturites"].astype(float),
                           "taux": data["taux"].astype(float)})
        else:
            raise ValueError(f"Methode sauvegardee inconnue: {methode}")
    return modele


def evaluer_leave_one_out(maturites: Iterable[float], taux: Iterable[float]) -> list[dict]:
    """Compare spline cubique et polynomes degres 2 et 3 par validation LOO.

    MAE/RMSE sont renvoyees en unite de taux decimal. Multiplier par 100
    pour les exprimer en points de pourcentage.
    """
    x, y = _validate_data(maturites, taux, minimum=4)
    methodes = [("spline", None), ("polynome", 2), ("polynome", 3)]
    lignes = []
    for methode, degre in methodes:
        erreurs = []
        for i in range(len(x)):
            x_train = np.delete(x, i)
            y_train = np.delete(y, i)
            modele = ajuster_courbe(x_train, y_train, methode=methode,
                                    degre=degre if degre is not None else 2)
            prediction = predire_taux(modele, x[i])
            erreurs.append(prediction - y[i])
        erreurs = np.asarray(erreurs, dtype=float)
        nom = "CubicSpline" if methode == "spline" else f"Polynome degre {degre}"
        lignes.append({"methode": nom,
                       "mae": float(np.mean(np.abs(erreurs))),
                       "rmse": float(np.sqrt(np.mean(erreurs ** 2)))})
    return lignes


# --- Garde-fou sur l'horizon de prediction (S5) ---------------------------------
# Avec 5 observations (1 a 5 ans), le polynome de degre 2 redescend apres ~7 ans
# (3,7 % a 10 ans, un taux negatif a 30 ans) et la spline explose : l'extrapolation
# lointaine n'a aucun sens financier. On n'autorise donc que quelques annees au-dela
# de la derniere maturite observee.
MARGE_EXTRAPOLATION = 2.0  # annees au-dela de la maturite maximale observee


def horizon_max(modele: dict, marge: float = MARGE_EXTRAPOLATION) -> float:
    """Maturite maximale (annees) pour laquelle une prediction est consideree fiable."""
    return float(modele["maturite_max"]) + float(marge)


def predire_taux_borne(modele: dict, maturites: Iterable[float] | float,
                       marge: float = MARGE_EXTRAPOLATION):
    """Comme predire_taux, mais refuse les maturites au-dela de l'horizon fiable.

    Leve ValueError si une maturite depasse horizon_max(modele, marge).
    """
    limite = horizon_max(modele, marge)
    if np.any(np.asarray(maturites, dtype=float) > limite):
        raise ValueError(
            f"Maturite hors du domaine fiable du modele : maximum {limite:g} ans "
            f"(donnees observees jusqu'a {float(modele['maturite_max']):g} ans)")
    return predire_taux(modele, maturites)
