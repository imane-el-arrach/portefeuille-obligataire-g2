"""Cas d'erreur et donnees invalides du module d'IA (src/courbe.py) - Semaine 6."""
from pathlib import Path
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.courbe import (ajuster_courbe, charger_modele, predire_taux,
                        predire_taux_borne, sauvegarder_modele)

X = [1, 2, 3, 4, 5]
Y = [0.0251256, 0.0302923, 0.0344538, 0.0373967, 0.0399136]


@pytest.fixture(scope="module")
def modele():
    return charger_modele()


# ---------- Chargement du modele ----------
def test_chargement_fichier_inexistant(tmp_path):
    with pytest.raises(FileNotFoundError):
        charger_modele(tmp_path / "absent.npz")


def test_aller_retour_sauvegarde_chargement(tmp_path):
    m = ajuster_courbe(X, Y, methode="polynome", degre=2)
    chemin = sauvegarder_modele(m, tmp_path / "copie.npz")
    recharge = charger_modele(chemin)
    assert predire_taux(recharge, [6, 7]) == pytest.approx(predire_taux(m, [6, 7]), abs=1e-12)


def test_le_modele_du_depot_est_celui_du_bootstrap(modele):
    """Le modele versionne dans models_ia/ correspond a un reajustement sur la courbe S2."""
    refait = ajuster_courbe(X, Y, methode="polynome", degre=2)
    assert predire_taux(modele, [6, 7]) == pytest.approx(predire_taux(refait, [6, 7]), abs=1e-5)


# ---------- Maturites invalides a predire ----------
@pytest.mark.parametrize("maturite", [0, -1, float("nan"), float("inf")])
def test_predire_refuse_maturites_invalides(modele, maturite):
    with pytest.raises(ValueError):
        predire_taux(modele, maturite)


@pytest.mark.parametrize("maturite", [0, -2, float("nan")])
def test_garde_fou_refuse_maturites_invalides(modele, maturite):
    with pytest.raises(ValueError):
        predire_taux_borne(modele, maturite)


def test_garde_fou_accepte_exactement_l_horizon(modele):
    """La limite est incluse : 7 ans est accepte, 7,01 ans est refuse."""
    assert np.isfinite(predire_taux_borne(modele, 7.0))
    with pytest.raises(ValueError):
        predire_taux_borne(modele, 7.01)


def test_garde_fou_message_indique_l_horizon(modele):
    with pytest.raises(ValueError, match="7"):
        predire_taux_borne(modele, 10)


# ---------- Donnees d'entrainement invalides ----------
def test_ajuster_longueurs_differentes():
    with pytest.raises(ValueError):
        ajuster_courbe([1, 2, 3], [0.02, 0.03], methode="polynome", degre=2)


def test_ajuster_trop_peu_de_points():
    with pytest.raises(ValueError):
        ajuster_courbe([1, 2], [0.02, 0.03], methode="polynome", degre=2)


def test_ajuster_maturite_negative():
    with pytest.raises(ValueError):
        ajuster_courbe([-1, 2, 3], [0.02, 0.03, 0.035], methode="polynome", degre=2)


def test_ajuster_methode_inconnue():
    with pytest.raises(ValueError):
        ajuster_courbe(X, Y, methode="foret_aleatoire")


def test_ajuster_degre_invalide():
    with pytest.raises(ValueError):
        ajuster_courbe(X, Y, methode="polynome", degre=0)
