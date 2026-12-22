"""Analyse de sensibilité du portefeuille obligataire - Groupe 2.
À lancer depuis la racine du dépôt :
    python scripts/analyse_sensibilite.py

Le script utilise les fonctions existantes de src/pricing.py.
Il applique un choc parallèle identique aux YTM des cinq obligations.
"""
from pathlib import Path
import csv
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.pricing import (
    prix,
    ytm_bissection,
    variation_prix_approx,
)

OBLIGATIONS = [
    {"nom": "OBL-1A", "maturite": 1, "coupon_pct": 2.0, "nominal": 100.0, "prix_marche": 99.5},
    {"nom": "OBL-2A", "maturite": 2, "coupon_pct": 2.5, "nominal": 100.0, "prix_marche": 99.0},
    {"nom": "OBL-3A", "maturite": 3, "coupon_pct": 3.0, "nominal": 100.0, "prix_marche": 98.8},
    {"nom": "OBL-4A", "maturite": 4, "coupon_pct": 3.3, "nominal": 100.0, "prix_marche": 98.5},
    {"nom": "OBL-5A", "maturite": 5, "coupon_pct": 3.5, "nominal": 100.0, "prix_marche": 98.0},
]
CHOCS_PCT = (-1.0, -0.5, 0.5, 1.0)


def calculer():
    valeur_initiale = sum(o["prix_marche"] for o in OBLIGATIONS)
    resultats = []

    for choc_pct in CHOCS_PCT:
        dy = choc_pct / 100.0
        valeur_exacte = 0.0
        valeur_duration = 0.0
        valeur_duration_convexite = 0.0

        for o in OBLIGATIONS:
            coupon = o["coupon_pct"] / 100.0 * o["nominal"]
            y = ytm_bissection(
                o["prix_marche"], coupon, o["nominal"], o["maturite"]
            )
            prix_initial = prix(y, coupon, o["nominal"], o["maturite"])
            prix_exact = prix(y + dy, coupon, o["nominal"], o["maturite"])

            valeur_exacte += prix_exact
            valeur_duration += prix_initial * (
                1 + variation_prix_approx(
                    y, coupon, o["nominal"], o["maturite"], dy,
                    avec_convexite=False
                )
            )
            valeur_duration_convexite += prix_initial * (
                1 + variation_prix_approx(
                    y, coupon, o["nominal"], o["maturite"], dy,
                    avec_convexite=True
                )
            )

        resultats.append({
            "choc_taux_points_pct": choc_pct,
            "valeur_initiale": valeur_initiale,
            "valeur_exacte": valeur_exacte,
            "variation_exacte_pct": (valeur_exacte / valeur_initiale - 1) * 100,
            "valeur_approx_duration": valeur_duration,
            "variation_duration_pct": (valeur_duration / valeur_initiale - 1) * 100,
            "valeur_approx_duration_convexite": valeur_duration_convexite,
            "variation_duration_convexite_pct": (
                valeur_duration_convexite / valeur_initiale - 1
            ) * 100,
        })

    return resultats


if __name__ == "__main__":
    rows = calculer()
    output = ROOT / "docs" / "analyse_sensibilite_resultats.csv"
    output.parent.mkdir(parents=True, exist_ok=True)

    with output.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Valeur initiale du portefeuille : {rows[0]['valeur_initiale']:.4f}")
    for row in rows:
        print(
            f"Choc {row['choc_taux_points_pct']:+.2f} point(s) : "
            f"exact={row['valeur_exacte']:.4f} "
            f"({row['variation_exacte_pct']:+.4f} %), "
            f"duration={row['variation_duration_pct']:+.4f} %, "
            f"duration+convexité={row['variation_duration_convexite_pct']:+.4f} %"
        )
    print(f"Résultats enregistrés dans : {output.relative_to(ROOT)}")
