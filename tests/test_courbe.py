from pathlib import Path
import sys
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.courbe import (ajuster_courbe, predire_taux, sauvegarder_modele,
                        charger_modele, evaluer_leave_one_out)

X = np.array([1, 2, 3, 4, 5], dtype=float)
Y = np.array([0.0251256281, 0.0302922619, 0.0344537505,
              0.0373967445, 0.0399135817], dtype=float)

def test_ajustement_polynome_et_prediction_finie():
    modele = ajuster_courbe(X, Y, methode="polynome", degre=2)
    pred = predire_taux(modele, [2, 3, 6])
    assert pred.shape == (3,)
    assert np.all(np.isfinite(pred))
    assert pred[1] == pytest.approx(Y[2], abs=2e-4)

def test_spline_reproduit_les_points_observes():
    modele = ajuster_courbe(X, Y, methode="spline")
    assert predire_taux(modele, X) == pytest.approx(Y, abs=1e-10)

def test_sauvegarde_et_rechargement(tmp_path):
    modele = ajuster_courbe(X, Y, methode="polynome", degre=2)
    path = sauvegarder_modele(modele, tmp_path / "courbe.npz")
    recharge = charger_modele(path)
    assert predire_taux(recharge, [6, 7, 10]) == pytest.approx(
        predire_taux(modele, [6, 7, 10]), abs=1e-12)

def test_leave_one_out_retourne_trois_methodes():
    resultats = evaluer_leave_one_out(X, Y)
    assert {r["methode"] for r in resultats} == {
        "CubicSpline", "Polynome degre 2", "Polynome degre 3"}
    assert all(r["mae"] >= 0 and r["rmse"] >= 0 for r in resultats)

def test_erreur_si_maturites_dupliquees():
    with pytest.raises(ValueError):
        ajuster_courbe([1, 2, 2], [0.01, 0.02, 0.03], methode="spline")

def test_erreur_si_taux_non_finis():
    with pytest.raises(ValueError):
        ajuster_courbe([1, 2, 3], [0.01, np.nan, 0.03])

def test_erreur_si_degre_trop_eleve():
    with pytest.raises(ValueError):
        ajuster_courbe([1, 2, 3], [0.01, 0.02, 0.03], degre=3)

def test_taux_sont_en_decimal():
    modele = ajuster_courbe(X, Y, degre=2)
    # Les taux du jeu sont autour de 2.5 a 4 %, soit 0.025 a 0.040 en decimal.
    assert 0.02 < predire_taux(modele, 3) < 0.05
