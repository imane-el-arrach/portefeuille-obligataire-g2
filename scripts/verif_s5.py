"""Vérification S5 des fonctions de src/pricing.py avec les 5 obligations du projet.
À lancer depuis la racine du dépôt :  python scripts/verif_s5.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.pricing import (analyser_obligation, analyser_portefeuille, courbe_zero_coupon,
                         bootstrap, prix_par_courbe_zc)

DONNEES = [  # nom, maturité, coupon %, nominal, prix de marché
    ("OBL-1A", 1, 2.0, 100, 99.5),
    ("OBL-2A", 2, 2.5, 100, 99.0),
    ("OBL-3A", 3, 3.0, 100, 98.8),
    ("OBL-4A", 4, 3.3, 100, 98.5),
    ("OBL-5A", 5, 3.5, 100, 98.0),
]
OBL = [dict(nom=n, maturite=m, taux_coupon_pct=c, nominal=N, prix_marche=p)
       for n, m, c, N, p in DONNEES]

print("=== 1) analyser_obligation ===")
for o in OBL:
    r = analyser_obligation(o["nominal"], o["taux_coupon_pct"], o["maturite"], o["prix_marche"])
    print(o["nom"], {k: round(v, 4) for k, v in r.items()})
    assert r["duration"] <= o["maturite"] + 1e-9, "Macaulay doit être <= maturité"
    assert abs(r["duration_modifiee"] - r["duration"] / (1 + r["ytm"] / 100)) < 1e-9

print("\n=== 2) analyser_portefeuille (référence rapport S2) ===")
pf = analyser_portefeuille(OBL)
print({k: round(v, 4) for k, v in pf.items()})
assert abs(pf["valeur_totale"] - 493.8) < 1e-6
assert abs(pf["duration"] - 2.8672) < 5e-4
assert abs(pf["duration_modifiee"] - 2.7689) < 5e-4
print("OK : 493,8 / 2,8672 / 2,7689")

print("\n=== 3) courbe_zero_coupon ===")
courbe = courbe_zero_coupon(OBL)
for l in courbe:
    print({k: round(v, 4) for k, v in l.items()})
dfs = [l["facteur_actualisation"] for l in courbe]
assert all(0 < d <= 1 for d in dfs), "DF doit être entre 0 et 1"
assert all(a > b for a, b in zip(dfs, dfs[1:])), "DF doit décroître"
assert abs(courbe[0]["taux_forward"] - courbe[0]["taux_zc"]) < 1e-9, "forward(0,1) = z1"

print("\n=== 4) Contrôle du bootstrap : prix recalculé = prix de marché ===")
z = bootstrap([(o["maturite"], o["taux_coupon_pct"], o["prix_marche"]) for o in OBL])
for o in OBL:
    p = prix_par_courbe_zc(z, o["taux_coupon_pct"], o["nominal"], o["maturite"])
    print(o["nom"], round(p, 4), "vs", o["prix_marche"])
    assert abs(p - o["prix_marche"]) < 1e-6

print("\nTOUS LES CONTRÔLES PASSENT")