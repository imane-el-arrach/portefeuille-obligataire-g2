import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import pricing as p


def test_obligation_au_pair():
    assert p.prix(0.05, 5, 100, 10) == pytest.approx(100.0, abs=1e-9)


def test_prix_decroissant_en_y():
    assert p.prix(0.02, 3, 100, 5) > p.prix(0.04, 3, 100, 5)


@pytest.mark.parametrize("y", [0.005, 0.02, 0.035, 0.08, 0.25])
@pytest.mark.parametrize("T", [1, 3, 5, 10])
def test_aller_retour_ytm(y, T):
    P = p.prix(y, 3.0, 100, T)
    assert p.ytm_bissection(P, 3.0, 100, T) == pytest.approx(y, abs=1e-6)


def test_ytm_pair_egal_coupon():
    assert p.ytm_bissection(100.0, 4.0, 100, 7) == pytest.approx(0.04, abs=1e-6)


def test_ytm_prix_incoherent_leve_erreur():
    with pytest.raises(ValueError):
        p.ytm_bissection(500.0, 2.0, 100, 3)


def test_duration_zero_coupon_egale_maturite():
    for T in (1, 4, 9):
        assert p.duration_macaulay(0.03, 0.0, 100, T) == pytest.approx(T, abs=1e-9)


def test_duration_macaulay_inferieure_ou_egale_maturite():
    for T in (2, 5, 10, 30):
        assert p.duration_macaulay(0.04, 4.0, 100, T) <= T + 1e-12


def test_duration_modifiee_relation():
    y = 0.035
    assert p.duration_modifiee(y, 3, 100, 5) == pytest.approx(p.duration_macaulay(y, 3, 100, 5) / (1 + y))


def test_duration_modifiee_vs_difference_finie():
    y, h = 0.03, 1e-6
    deriv = (p.prix(y + h, 3, 100, 5) - p.prix(y - h, 3, 100, 5)) / (2 * h)
    assert p.duration_modifiee(y, 3, 100, 5) == pytest.approx(-deriv / p.prix(y, 3, 100, 5), rel=1e-6)


def test_convexite_vs_difference_finie():
    y, h = 0.03, 1e-4
    d2 = (p.prix(y + h, 3, 100, 5) - 2 * p.prix(y, 3, 100, 5) + p.prix(y - h, 3, 100, 5)) / h ** 2
    assert p.convexite(y, 3, 100, 5) == pytest.approx(d2 / p.prix(y, 3, 100, 5), rel=1e-4)


def test_convexite_ameliore_approximation():
    y, dy = 0.03, 0.01
    exact = p.variation_prix_exacte(y, 3, 100, 10, dy)
    e1 = abs(exact - p.variation_prix_approx(y, 3, 100, 10, dy, avec_convexite=False))
    e2 = abs(exact - p.variation_prix_approx(y, 3, 100, 10, dy, avec_convexite=True))
    assert e2 < e1


def test_bootstrap_redonne_prix_de_marche():
    z_attendue = {1: 0.02, 2: 0.03, 3: 0.035}
    bonds = [
        (T, c, p.prix_par_courbe_zc(z_attendue, c, 100, T))
        for T, c in [(1, 2.0), (2, 3.0), (3, 4.0)]
    ]
    z = p.bootstrap(bonds)
    for T, c, P in bonds:
        assert p.prix_par_courbe_zc(z, c, 100, T) == pytest.approx(P, abs=1e-9)


def test_bootstrap_un_an():
    z = p.bootstrap([(1, 2.0, 99.5)])
    assert z[1] == pytest.approx(102.0 / 99.5 - 1.0)


def test_bootstrap_maturite_manquante():
    with pytest.raises(ValueError):
        p.bootstrap([(1, 2.0, 99.5), (3, 3.0, 98.8)])


def test_facteurs_et_forward_coherents():
    z = {1: 0.02, 2: 0.03, 3: 0.035}
    df = p.discount_factors(z)
    fwd = p.taux_forward(z)
    assert df[2] == pytest.approx(1 / 1.03 ** 2)
    assert fwd[(0, 1)] == pytest.approx(z[1])
    assert (1 + z[2]) ** 2 == pytest.approx((1 + z[1]) * (1 + fwd[(1, 2)]))


def test_duration_portefeuille():
    assert p.duration_portefeuille([2.0, 4.0], [100, 300]) == pytest.approx(3.5)



# analyser_obligation (valeurs du rapport S2)
def test_analyser_obl_1a():
    r = p.analyser_obligation(100, 2.0, 1, 99.5)
    assert r["ytm"] == pytest.approx(2.5126, abs=1e-4)
    assert r["duration"] == pytest.approx(1.0)


def test_analyser_obl_5a():
    r = p.analyser_obligation(100, 3.5, 5, 98.0)
    assert r["ytm"] == pytest.approx(3.9486, abs=1e-4)
    assert r["duration"] == pytest.approx(4.6692, abs=1e-4)
    assert r["duration_modifiee"] == pytest.approx(4.4919, abs=1e-4)
    assert r["convexite"] == pytest.approx(25.33, abs=1e-2)


def test_analyser_coherent_avec_fonctions_unitaires():
    r = p.analyser_obligation(100, 3.0, 3, 98.8)
    y = r["ytm"] / 100
    assert r["duration_modifiee"] == pytest.approx(p.duration_modifiee(y, 3.0, 100, 3))
    assert r["convexite"] == pytest.approx(p.convexite(y, 3.0, 100, 3))


@pytest.mark.parametrize("args", [
    (100, 3.5, 5, -1.0),
    (100, 3.5, 5, 0.0),
    (100, 3.5, 5, 500.0),
    (100, 3.5, 0, 98.0),
    (0, 3.5, 5, 98.0),
    (100, -1.0, 5, 98.0),
])
def test_analyser_donnees_incoherentes(args):
    with pytest.raises(ValueError):
        p.analyser_obligation(*args)
        


# analyser_portefeuille et courbe_zero_coupon (valeurs du rapport S2)
OBLIGATIONS_S2 = [
    {"nominal": 100, "taux_coupon_pct": 2.0, "maturite": 1, "prix_marche": 99.5},
    {"nominal": 100, "taux_coupon_pct": 2.5, "maturite": 2, "prix_marche": 99.0},
    {"nominal": 100, "taux_coupon_pct": 3.0, "maturite": 3, "prix_marche": 98.8},
    {"nominal": 100, "taux_coupon_pct": 3.3, "maturite": 4, "prix_marche": 98.5},
    {"nominal": 100, "taux_coupon_pct": 3.5, "maturite": 5, "prix_marche": 98.0},
]


def test_portefeuille_s2():
    r = p.analyser_portefeuille(OBLIGATIONS_S2)
    assert r["valeur_totale"] == pytest.approx(493.8, abs=1e-6)
    assert r["duration"] == pytest.approx(2.8672, abs=1e-4)
    assert r["duration_modifiee"] == pytest.approx(2.7689, abs=1e-4)


def test_portefeuille_une_obligation_egale_analyser_obligation():
    r1 = p.analyser_obligation(100, 3.5, 5, 98.0)
    r = p.analyser_portefeuille([OBLIGATIONS_S2[4]])
    assert r["valeur_totale"] == pytest.approx(98.0)
    assert r["duration"] == pytest.approx(r1["duration"])
    assert r["duration_modifiee"] == pytest.approx(r1["duration_modifiee"])


def test_portefeuille_quantites():
    obl = [dict(o, quantite=2) for o in OBLIGATIONS_S2]
    r = p.analyser_portefeuille(obl)
    assert r["valeur_totale"] == pytest.approx(2 * 493.8)
    assert r["duration"] == pytest.approx(2.8672, abs=1e-4)  # poids identiques


def test_portefeuille_vide_ou_incoherent():
    with pytest.raises(ValueError):
        p.analyser_portefeuille([])
    with pytest.raises(ValueError):
        p.analyser_portefeuille([{"nominal": 100, "maturite": 2}])
    with pytest.raises(ValueError):
        p.analyser_portefeuille([dict(OBLIGATIONS_S2[0], prix_marche=-5)])


def test_courbe_zc_s2():
    c = p.courbe_zero_coupon(OBLIGATIONS_S2)
    assert [x["maturite"] for x in c] == [1, 2, 3, 4, 5]
    assert c[0]["taux_zc"] == pytest.approx(2.5126, abs=1e-4)
    assert c[4]["taux_zc"] == pytest.approx(3.9914, abs=1e-4)
    assert c[0]["taux_forward"] == pytest.approx(c[0]["taux_zc"])
    assert c[4]["taux_forward"] == pytest.approx(5.0042, abs=1e-4)
    assert c[0]["facteur_actualisation"] == pytest.approx(0.97549, abs=1e-5)


def test_courbe_zc_coherence_df_et_forward():
    c = p.courbe_zero_coupon(OBLIGATIONS_S2)
    for prec, cur in zip(c, c[1:]):
        f = prec["facteur_actualisation"] / cur["facteur_actualisation"] - 1
        assert cur["taux_forward"] == pytest.approx(100 * f)


def test_courbe_zc_erreurs():
    with pytest.raises(ValueError):
        p.courbe_zero_coupon([])
    with pytest.raises(ValueError):  # maturité 1 manquante
        p.courbe_zero_coupon(OBLIGATIONS_S2[1:])
    with pytest.raises(ValueError):  # nominaux différents
        p.courbe_zero_coupon([OBLIGATIONS_S2[0], dict(OBLIGATIONS_S2[1], nominal=200)])