"""Tests du modele IA sauvegarde (models_ia/courbe.npz) et du garde-fou d'horizon."""
from pathlib import Path
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.courbe import (DEFAULT_MODEL_PATH, charger_modele, horizon_max,
                        predire_taux, predire_taux_borne)

# Courbe zero-coupon du bootstrap (rapport S2), en decimal
X = np.array([1, 2, 3, 4, 5], dtype=float)
Y = np.array([0.0251256281, 0.0302922619, 0.0344537505,
              0.0373967445, 0.0399135817], dtype=float)


@pytest.fixture(scope="module")
def modele():
    return charger_modele()


def test_fichier_modele_existe_et_se_charge(modele):
    assert Path(DEFAULT_MODEL_PATH).is_file()
    assert modele["methode"] == "polynome"
    assert modele["degre"] == 2
    assert modele["maturite_min"] == 1.0
    assert modele["maturite_max"] == 5.0


def test_modele_retrouve_les_points_d_entrainement(modele):
    # Un polynome de degre 2 ne passe pas exactement par 5 points : on tolere 0,02 point de %
    assert predire_taux(modele, X) == pytest.approx(Y, abs=2e-4)


def test_predictions_en_decimal_et_plausibles(modele):
    pred = predire_taux(modele, [6, 7])
    assert np.all(np.isfinite(pred))
    assert np.all((pred > 0.02) & (pred < 0.06))  # 2 % a 6 %, donc bien du decimal


def test_courbe_croissante_jusqu_a_7_ans(modele):
    pred = predire_taux(modele, [1, 2, 3, 4, 5, 6, 7])
    assert np.all(np.diff(pred) > 0)


def test_horizon_max(modele):
    assert horizon_max(modele) == 7.0
    assert horizon_max(modele, marge=1) == 6.0


def test_garde_fou_identique_dans_le_domaine(modele):
    maturites = [1, 3, 6, 7]
    assert predire_taux_borne(modele, maturites) == pytest.approx(
        predire_taux(modele, maturites), abs=1e-15)


@pytest.mark.parametrize("maturite", [7.5, 10, 30])
def test_garde_fou_refuse_les_maturites_trop_lointaines(modele, maturite):
    with pytest.raises(ValueError):
        predire_taux_borne(modele, maturite)


def test_garde_fou_refuse_si_une_seule_maturite_depasse(modele):
    with pytest.raises(ValueError):
        predire_taux_borne(modele, [6, 7, 10])


def test_justification_du_garde_fou(modele):
    """Documente pourquoi le garde-fou existe : sans lui, l'extrapolation lointaine
    de ce modele est absurde (le polynome redescend, puis devient negatif)."""
    assert predire_taux(modele, 10) < predire_taux(modele, 7)
    assert predire_taux(modele, 30) < 0
